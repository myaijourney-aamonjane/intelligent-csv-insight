"""Data Analysis Agent – executes data analysis using dynamic Python Pandas Code Execution & fallbacks."""
from __future__ import annotations

import json
from pathlib import Path
import re
import traceback

import pandas as pd
import numpy as np

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from app.config import get_settings
from app.database import SessionLocal
from app.routers.settings import get_agent_model_config
from app.services.multi_table_service import smart_join, read_csv_safe
from app.agents.query_interpretation_agent import _extract_top_n, _strip_accents


def _is_ascending(question: str) -> bool:
    """True when the question ranks from the smallest upwards ('menor', 'mais baixo')."""
    q = _strip_accents(question)
    asc = any(k in q for k in ("menor", "menores", "mais baixo", "mais baixos", "menos"))
    desc = any(k in q for k in ("maior", "maiores", "mais alto", "mais altos", "melhor", "melhores", "mais"))
    return asc and not desc


def _build_text_summary(df: pd.DataFrame, metrics: list[str]) -> str:
    """Deterministic prose summary for pure-text responses (LLM-free fallback)."""
    lines = [
        f"O dataset contém {len(df):,} registos e {len(df.columns)} colunas.",
    ]
    for col in df.columns[:5]:
        nunique = df[col].nunique()
        lines.append(f"A coluna '{col}' tem {nunique:,} valores únicos.")
    for col in metrics[:3]:
        try:
            s = df[col].dropna()
            if len(s) == 0:
                continue
            lines.append(
                f"'{col}': total {s.sum():,.2f}, média {s.mean():,.2f}, "
                f"mínimo {s.min():,.2f} e máximo {s.max():,.2f}."
            )
        except Exception:
            continue
    return " ".join(lines)


class DataAnalysisAgent:
    """Execute Pandas analysis dynamically via LLM Code Generation or robust fallbacks."""

    def __init__(self, model_name: str | None = None):
        settings = get_settings()

        if not model_name:
            try:
                db = SessionLocal()
                try:
                    cfg = get_agent_model_config(db, "DataAnalysisAgent")
                    model_name = cfg["model_name"]
                finally:
                    db.close()
            except Exception:
                model_name = settings.openrouter_model

        self.model_name = model_name or settings.openrouter_model
        self.llm = ChatOpenAI(
            openai_api_key=settings.openrouter_api_key,
            openai_api_base="https://openrouter.ai/api/v1",
            model_name=self.model_name,
            temperature=0.0,
            max_tokens=600,
        )

    def run(self, intent: dict, csv_files: list[str], base_dir: Path, metadata: dict | None = None) -> dict:
        """
        Returns:
        {
          "data": [...rows as dicts...] or scalar value,
          "columns": [...],
          "summary_text": "...",
          "error": null | "..."
        }
        """
        relations: list[dict] = (metadata or {}).get("relations", [])

        if relations and len(csv_files) > 1:
            # Multi-table mode: smart JOIN
            try:
                df, join_log = smart_join(csv_files, base_dir, relations)
                join_description = " | ".join(join_log)
            except Exception:
                df = None
                join_description = ""
                relations = []
        else:
            df = None
            join_description = ""

        if df is None or df.empty:
            # Fallback to original concat
            dfs: list[pd.DataFrame] = []
            for csv_name in csv_files:
                path = self._find(base_dir, csv_name)
                if path:
                    try:
                        dfs.append(read_csv_safe(path))
                    except Exception:
                        pass
            if not dfs:
                return {"data": [], "columns": [], "summary_text": "Nenhum dado disponível.", "error": "no_data"}
            df = pd.concat(dfs, ignore_index=True)

        # 1. Try Code Generation & Execution first
        try:
            code_result = self._generate_and_execute(df, intent, join_description)
            if code_result and code_result.get("data") is not None and not code_result.get("error"):
                return code_result
        except Exception:
            pass

        # 2. Robust Fallback to standard Pandas logic
        try:
            return self._execute_fallback(df, intent)
        except Exception as exc:
            return {"data": [], "columns": [], "summary_text": str(exc), "error": str(exc)}

    def _find(self, base: Path, name: str) -> Path | None:
        p = base / name
        if p.exists():
            return p
        found = list(base.rglob(name))
        return found[0] if found else None

    def _generate_and_execute(self, df: pd.DataFrame, intent: dict, join_description: str = "") -> dict | None:
        """Generate Python Pandas snippet and execute in isolated scope."""
        cols_summary = [{"name": c, "dtype": str(df[c].dtype)} for c in df.columns[:20]]
        question = intent.get("raw_question", "")

        join_context = ""
        if join_description:
            join_context = (
                f"\nNota: Os dados já foram consolidados através de JOINs automáticos: {join_description}. "
                "O DataFrame 'df' já contém os dados relacionados de múltiplas tabelas.\n"
            )

        system = (
            "Você é um cientista de dados sénior perito em Python e Pandas. "
            "Escreva APENAS código Python executável que filtre, agrupe ou analise o DataFrame 'df' "
            "e armazene a resposta final num DataFrame chamado 'result_df' e um texto explicativo curto na variável 'summary_text'.\n"
            + join_context +
            "Diretrizes:\n"
            "1. Trabalhe sempre no DataFrame 'df'.\n"
            "2. 'result_df' deve ser um DataFrame Pandas com os resultados.\n"
            "3. 'summary_text' deve ser uma string com a síntese do resultado em português.\n"
            "4. Responda APENAS com o código Python dentro de fita de código ```python ... ```, sem explicações."
        )

        human = (
            f"Pergunta: {question}\n"
            f"Intenção: {json.dumps(intent, ensure_ascii=False)}\n"
            f"Estatuto/Colunas de df: {json.dumps(cols_summary, ensure_ascii=False)}\n"
            f"Amostra de 3 linhas: {df.head(3).to_dict('records')}"
        )

        response = self.llm.invoke([SystemMessage(content=system), HumanMessage(content=human)])
        raw_code = response.content.strip()

        if "```" in raw_code:
            raw_code = raw_code.split("```")[1]
            if raw_code.startswith("python"):
                raw_code = raw_code[6:]

        # Safe execution namespace
        local_scope = {
            "df": df.copy(),
            "pd": pd,
            "np": np,
            "result_df": None,
            "summary_text": "",
        }

        exec(raw_code, {"pd": pd, "np": np}, local_scope)

        res_df = local_scope.get("result_df")
        summary_text = local_scope.get("summary_text", "")

        if isinstance(res_df, pd.DataFrame):
            # Safeguard: if the generated code ignored an explicit Top-N in the
            # question, enforce it here so the answer is never incomplete.
            top_n = intent.get("top_n") or _extract_top_n(intent.get("raw_question", ""))
            if top_n and len(res_df) > int(top_n):
                num_metrics = res_df.select_dtypes(include=[np.number]).columns.tolist()
                res_df = res_df.nlargest(int(top_n), num_metrics[0]) if num_metrics else res_df.head(int(top_n))
            res_df = res_df.head(100).fillna("")
            return {
                "data": res_df.to_dict("records"),
                "columns": res_df.columns.tolist(),
                "summary_text": str(summary_text) or f"Análise concluída com {len(res_df)} resultados.",
                "error": None,
            }
        return None

    def _execute_fallback(self, df: pd.DataFrame, intent: dict) -> dict:
        intent_type = intent.get("intent", "general")
        groupby = intent.get("groupby", [])
        metrics = intent.get("metrics", [])
        filters = intent.get("filters", {})
        top_n = intent.get("top_n")
        time_col = intent.get("time_column")

        # Recover an explicit Top-N directly from the raw question when the
        # intent extraction missed it (e.g. "Que 3 fornecedores receberam maior valor").
        raw_question = intent.get("raw_question", "") or ""
        if not top_n:
            top_n = _extract_top_n(raw_question)

        # Apply filters
        for col, val in (filters or {}).items():
            if col in df.columns:
                df = df[df[col].astype(str).str.contains(str(val), case=False, na=False)]

        # Determine numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        target_metrics = [m for m in (metrics or []) if m in df.columns] or numeric_cols[:3]

        # Pure textual summary requested (no table/chart)
        if intent.get("text_requested"):
            summary = _build_text_summary(df, target_metrics)
            return {
                "data": [],
                "columns": [],
                "summary_text": summary,
                "error": None,
            }

        if not target_metrics:
            chunk = df.head(50)
            return {
                "data": chunk.fillna("").to_dict("records"),
                "columns": chunk.columns.tolist(),
                "summary_text": f"Mostrando as primeiras {len(chunk)} linhas do dataset.",
                "error": None,
            }

        if groupby and all(g in df.columns for g in groupby):
            result_df = df.groupby(groupby)[target_metrics].sum(numeric_only=True).reset_index()
            if top_n:
                result_df = result_df.nlargest(int(top_n), target_metrics[0])
                summary = (
                    f"Top {top_n} {', '.join(groupby)} por {target_metrics[0]}: "
                    f"{len(result_df)} grupos. Total de {target_metrics[0]}: {df[target_metrics[0]].sum():,.2f}"
                )
            else:
                # Default ranking: highest value first (ascending only for "menor"-type questions)
                result_df = result_df.sort_values(target_metrics[0], ascending=_is_ascending(raw_question))
                summary = (
                    f"Agrupado por {', '.join(groupby)}: "
                    f"{len(result_df)} grupos. "
                    f"Total de {target_metrics[0]}: {df[target_metrics[0]].sum():,.2f}"
                )
        elif (intent_type == "top_n" or top_n) and top_n:
            result_df = df.nlargest(int(top_n), target_metrics[0])
            summary = f"Top {top_n} por {target_metrics[0]}."
        elif intent_type in ("trend", "time_series") and time_col and time_col in df.columns:
            df[time_col] = pd.to_datetime(df[time_col], errors="coerce")
            result_df = df.groupby(df[time_col].dt.to_period("M").astype(str))[target_metrics].sum(numeric_only=True).reset_index()
            result_df.rename(columns={time_col: "Período"}, inplace=True)
            summary = f"Evolução temporal de {', '.join(target_metrics)} por mês."
        else:
            desc = df[target_metrics].describe().round(2)
            return {
                "data": desc.reset_index().to_dict("records"),
                "columns": ["Estatística"] + target_metrics,
                "summary_text": f"Estatísticas descritivas: {len(df)} registos analisados.",
                "error": None,
            }

        return {
            "data": result_df.fillna("").to_dict("records"),
            "columns": result_df.columns.tolist(),
            "summary_text": summary,
            "error": None,
        }
