"""CrewAI orchestrator – coordinates all agents for a query using asyncio.to_thread and a persistent SQLite Cache."""
from __future__ import annotations

import asyncio
import hashlib
import json
import time
from pathlib import Path
import traceback as tb

from sqlalchemy import delete

from app.config import get_settings
from app.database import SessionLocal
from app.models import AgentMetricLog, QueryCache
from app.services.log_service import log as system_log
from app.agents.query_interpretation_agent import QueryInterpretationAgent
from app.agents.data_analysis_agent import DataAnalysisAgent
from app.agents.visualization_agent import VisualizationAgent
from app.agents.insight_agent import InsightAgent


# Max number of cached entries kept in the DB (LRU-ish by created_at).
MAX_CACHE_ITEMS = 200


def _get_cache_key(dataset_id: int | str, question: str) -> str:
    norm_q = question.strip().lower()
    raw = f"{dataset_id}:{norm_q}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _cache_get(cache_key: str) -> dict | None:
    """Fetch a cached response from SQLite (None when absent)."""
    db = SessionLocal()
    try:
        row = db.query(QueryCache).filter(QueryCache.cache_key == cache_key).first()
        if not row:
            return None
        return {
            "content": row.content,
            "response_type": row.response_type,
            "chart_data": json.loads(row.chart_data) if row.chart_data else None,
            "table_data": json.loads(row.table_data) if row.table_data else None,
            "insights": json.loads(row.insights) if row.insights else [],
        }
    except Exception:
        return None
    finally:
        db.close()


def _cache_put(cache_key: str, dataset_id: int, question: str, result: dict) -> None:
    """Persist a response in the SQLite cache and evict the oldest entries beyond MAX_CACHE_ITEMS."""
    db = SessionLocal()
    try:
        row = db.query(QueryCache).filter(QueryCache.cache_key == cache_key).first()
        if row is None:
            row = QueryCache(cache_key=cache_key, dataset_id=dataset_id, question=question)
            db.add(row)
        row.content = result.get("content", "")
        row.response_type = result.get("response_type", "text")
        row.chart_data = json.dumps(result.get("chart_data"), ensure_ascii=False) if result.get("chart_data") else None
        row.table_data = json.dumps(result.get("table_data"), ensure_ascii=False) if result.get("table_data") else None
        row.insights = json.dumps(result.get("insights"), ensure_ascii=False) if result.get("insights") else None
        db.commit()

        # Evict oldest entries beyond the max size (keep the most recent MAX_CACHE_ITEMS)
        stale_ids = [
            (rid,)
            for (rid,) in db.query(QueryCache.id)
            .order_by(QueryCache.created_at.desc())
            .offset(MAX_CACHE_ITEMS)
            .all()
        ]
        if stale_ids:
            db.execute(
                delete(QueryCache).where(QueryCache.id.in_([rid for (rid,) in stale_ids]))
            )
            db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def _cache_delete_dataset(dataset_id: int) -> None:
    """Remove all cached responses belonging to a dataset (e.g. on dataset deletion)."""
    db = SessionLocal()
    try:
        db.execute(delete(QueryCache).where(QueryCache.dataset_id == dataset_id))
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def _filter_cached_question_blocks(insights: list[dict], asked_questions: list[str]) -> list[dict]:
    """Drop suggested-question blocks from a cached response that repeat questions already asked.

    A cached response keeps the follow-ups that were fresh when it was first
    generated; if the user has since asked one of them in the session, it is
    removed here so suggestions never repeat prior questions.
    """
    if not insights or not asked_questions:
        return insights
    from app.agents.insight_agent import InsightAgent

    filtered: list[dict] = []
    for block in insights:
        if isinstance(block, dict) and block.get("type") == "questions":
            qs = block.get("questions") or []
            keep = InsightAgent._dedupe_questions("", qs, asked_questions)
            if keep:
                filtered.append({**block, "questions": keep})
            continue
        filtered.append(block)
    return filtered


def _estimate_tokens(text_input: str | dict | list | None) -> int:
    if not text_input:
        return 0
    if isinstance(text_input, (dict, list)):
        raw = json.dumps(text_input, ensure_ascii=False)
    else:
        raw = str(text_input)
    return max(1, len(raw) // 4)


def _record_metric(agent_name: str, duration_ms: float, prompt_tokens: int = 0, completion_tokens: int = 0, was_cached: bool = False):
    """Record execution latency, token counts and cache status to SQLite."""
    try:
        db = SessionLocal()
        try:
            total_tokens = prompt_tokens + completion_tokens
            metric = AgentMetricLog(
                agent_name=agent_name,
                duration_ms=round(duration_ms, 2),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                estimated_cost_usd=0.0,  # All active catalog models are free LLMs
                was_cached=was_cached,
            )
            db.add(metric)
            db.commit()
        finally:
            db.close()
    except Exception as e:
        system_log(
            "ERROR",
            "crew._record_metric",
            f"Falha ao registar métrica do agente {agent_name}: {e}",
            details={"agent_name": agent_name},
        )


async def run_query_crew(
    question: str,
    dataset,
    asked_questions: list[str] | None = None,
    progress_cb=None,
) -> dict:
    """
    Orchestrate: QueryInterpretation → DataAnalysis → Visualization → Insight.
    Upload and DataUnderstanding agents run at upload time.

    ``asked_questions`` are prior user questions in the session, used by the
    InsightAgent to avoid repeating follow-up questions already asked.

    ``progress_cb`` (optional) is an async callable ``(stage, message)`` awaited
    between pipeline stages so callers can stream incremental progress.

    Returns a dict with: content, response_type, chart_data, table_data, insights.
    """
    cache_key = _get_cache_key(getattr(dataset, "id", 0), question)
    cached = await asyncio.to_thread(_cache_get, cache_key)
    if cached is not None:
        # Cached follow-ups may repeat questions the user has already asked in
        # this session → filter them before serving.
        if asked_questions:
            cached = {**cached, "insights": _filter_cached_question_blocks(cached.get("insights") or [], asked_questions)}
        # Record cache hit telemetry
        await asyncio.to_thread(_record_metric, "QUERY_CACHE", 0.5, 0, 0, True)
        system_log(
            "INFO",
            "crew.QUERY_CACHE",
            f"Resposta servida da cache para o dataset {getattr(dataset, 'id', 0)}.",
            details={"dataset_id": getattr(dataset, "id", 0)},
        )
        return cached

    try:
        res = await _run_query_pipeline(question, dataset, asked_questions, progress_cb)
    except Exception as exc:
        system_log(
            "CRITICAL",
            "crew.run_query_crew",
            f"{type(exc).__name__}: {exc}",
            details={"dataset_id": getattr(dataset, "id", 0)},
            traceback=tb.format_exc(),
        )
        raise

    # Persist in the SQLite cache (survives restarts)
    await asyncio.to_thread(
        _cache_put, cache_key, getattr(dataset, "id", 0), question, res
    )
    return res


async def _run_query_pipeline(
    question: str,
    dataset,
    asked_questions: list[str] | None = None,
    progress_cb=None,
) -> dict:
    settings = get_settings()
    base_dir = Path(dataset.storage_path)
    csv_files = json.loads(dataset.csv_files or "[]")
    metadata = json.loads(dataset.metadata_json or "{}")

    # Guard: rebuild column metadata when it is stale/empty (e.g. datasets loaded
    # before the DataUnderstandingAgent existed). Without real columns the intent
    # agent cannot map words like "fornecedor"/"valor" to actual dataset columns.
    if not (metadata.get("columns") or []) and csv_files:
        try:
            from app.agents.data_understanding_agent import DataUnderstandingAgent
            rebuilt = await asyncio.to_thread(
                DataUnderstandingAgent().run, csv_files, None, base_dir
            )
            metadata["columns"] = rebuilt.get("columns", [])
            metadata["relations"] = rebuilt.get("relations", [])
            if not metadata.get("dict_content"):
                metadata["dict_content"] = rebuilt.get("dict_content", "")
            system_log(
                "INFO",
                "crew.run_query_crew",
                f"Metadados de colunas regenerados para o dataset {getattr(dataset, 'id', 0)}.",
                details={"dataset_id": getattr(dataset, "id", 0), "columns": len(metadata["columns"])},
            )
            # Persist so subsequent queries don't re-run the DataUnderstandingAgent.
            try:
                from app.repositories import SQLiteDatasetRepository
                from app.database import AsyncSessionFactory

                async with AsyncSessionFactory() as db:
                    await SQLiteDatasetRepository(db).update_metadata(
                        int(getattr(dataset, "id", 0)),
                        json.dumps(metadata, ensure_ascii=False),
                        getattr(dataset, "row_count", 0),
                        getattr(dataset, "col_count", 0),
                    )
                    await db.commit()
            except Exception as exc:
                system_log(
                    "WARNING",
                    "crew.run_query_crew",
                    f"Falha ao persistir metadados regenerados: {exc!r}",
                    details={"dataset_id": getattr(dataset, "id", 0)},
                )
        except Exception:
            pass

    if progress_cb:
        await progress_cb("query_interpretation", "A interpretar a pergunta...")

    # 1. Query Interpretation
    interpretation_agent = QueryInterpretationAgent()
    p_tok_1 = _estimate_tokens(question) + _estimate_tokens(metadata)
    t0 = time.perf_counter()
    intent = await asyncio.to_thread(
        interpretation_agent.run,
        question,
        metadata,
    )
    t1 = time.perf_counter()
    dur_1 = (t1 - t0) * 1000
    c_tok_1 = _estimate_tokens(intent)
    await asyncio.to_thread(_record_metric, "QueryInterpretationAgent", dur_1, p_tok_1, c_tok_1, False)

    if progress_cb:
        await progress_cb("data_analysis", "A analisar os dados...")

    # 2. Data Analysis
    analysis_agent = DataAnalysisAgent()
    p_tok_2 = _estimate_tokens(intent) + _estimate_tokens(csv_files)
    t0 = time.perf_counter()
    analysis_result = await asyncio.to_thread(
        analysis_agent.run,
        intent,
        csv_files,
        base_dir,
        metadata,
    )

    t1 = time.perf_counter()
    dur_2 = (t1 - t0) * 1000
    c_tok_2 = _estimate_tokens(analysis_result)
    await asyncio.to_thread(_record_metric, "DataAnalysisAgent", dur_2, p_tok_2, c_tok_2, False)

    if progress_cb:
        await progress_cb("visualization", "A gerar a visualização...")

    # 3. Visualization
    viz_agent = VisualizationAgent()
    p_tok_3 = _estimate_tokens(intent) + _estimate_tokens(analysis_result)
    t0 = time.perf_counter()
    viz_result = await asyncio.to_thread(
        viz_agent.run,
        intent,
        analysis_result,
    )
    t1 = time.perf_counter()
    dur_3 = (t1 - t0) * 1000
    c_tok_3 = _estimate_tokens(viz_result)
    await asyncio.to_thread(_record_metric, "VisualizationAgent", dur_3, p_tok_3, c_tok_3, False)

    if progress_cb:
        await progress_cb("insight", "A gerar insights e observações...")

    # 4. Insights
    insight_agent = InsightAgent()
    p_tok_4 = _estimate_tokens(question) + _estimate_tokens(analysis_result) + _estimate_tokens(viz_result)
    t0 = time.perf_counter()
    insights = await asyncio.to_thread(
        insight_agent.run,
        question,
        analysis_result,
        viz_result,
        asked_questions,
    )
    t1 = time.perf_counter()
    dur_4 = (t1 - t0) * 1000
    c_tok_4 = _estimate_tokens(insights)
    await asyncio.to_thread(_record_metric, "InsightAgent", dur_4, p_tok_4, c_tok_4, False)

    res = {
        "content": viz_result.get("content", analysis_result.get("summary_text", "")),
        "response_type": viz_result.get("response_type", "text"),
        "chart_data": viz_result.get("chart_data"),
        "table_data": viz_result.get("table_data"),
        "insights": insights,
    }

    system_log(
        "INFO",
        "crew.run_query_crew",
        f"Pipeline concluído para o dataset {getattr(dataset, 'id', 0)}.",
        details={"dataset_id": getattr(dataset, "id", 0), "response_type": res.get("response_type")},
    )

    return res
