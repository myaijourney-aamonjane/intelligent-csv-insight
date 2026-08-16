"""Router for Agent LLM Model Settings and Free LLM Catalog."""
from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db, SessionLocal
from app.models import AgentModelSetting, AgentMetricLog
from app.config import get_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/metrics")
async def get_agent_metrics(db: AsyncSession = Depends(get_db)):
    """Return aggregated execution statistics, agent performance breakdown, and recent execution logs."""
    # 1. Total records
    res_total = await db.execute(select(func.count(AgentMetricLog.id)))
    total_logs = res_total.scalar_one_or_none() or 0

    if total_logs == 0:
        return {
            "summary": {
                "total_executions": 0,
                "cache_hits": 0,
                "cache_hit_rate": 0.0,
                "total_tokens": 0,
                "total_cost_usd": 0.0,
                "avg_latency_ms": 0.0,
            },
            "agent_stats": [],
            "recent_logs": [],
        }

    # 2. Cache Hits
    res_cache = await db.execute(select(func.count(AgentMetricLog.id)).where(AgentMetricLog.was_cached == True))
    cache_hits = res_cache.scalar_one_or_none() or 0
    cache_hit_rate = round((cache_hits / total_logs) * 100, 1)

    # 3. Total Tokens & Average Latency (excluding cache hits for true execution speed)
    res_agg = await db.execute(
        select(
            func.sum(AgentMetricLog.total_tokens),
            func.avg(AgentMetricLog.duration_ms),
        ).where(AgentMetricLog.was_cached == False)
    )
    total_tok, avg_lat = res_agg.first() or (0, 0.0)
    total_tokens = total_tok or 0
    avg_latency_ms = round(avg_lat or 0.0, 2)

    # 4. Agent-by-Agent stats
    res_agents = await db.execute(
        select(
            AgentMetricLog.agent_name,
            func.count(AgentMetricLog.id).label("count"),
            func.avg(AgentMetricLog.duration_ms).label("avg_duration"),
            func.sum(AgentMetricLog.total_tokens).label("sum_tokens"),
        )
        .where(AgentMetricLog.was_cached == False)
        .group_by(AgentMetricLog.agent_name)
    )
    agent_stats = []
    for row in res_agents.all():
        agent_stats.append({
            "agent_name": row.agent_name,
            "execution_count": row.count,
            "avg_duration_ms": round(row.avg_duration or 0.0, 2),
            "total_tokens": row.sum_tokens or 0,
        })

    # 5. Recent Logs (last 20)
    res_recent = await db.execute(
        select(AgentMetricLog)
        .order_by(AgentMetricLog.created_at.desc())
        .limit(20)
    )
    recent_logs = []
    for log in res_recent.scalars().all():
        recent_logs.append({
            "id": log.id,
            "agent_name": log.agent_name,
            "duration_ms": log.duration_ms,
            "prompt_tokens": log.prompt_tokens,
            "completion_tokens": log.completion_tokens,
            "total_tokens": log.total_tokens,
            "estimated_cost_usd": log.estimated_cost_usd,
            "was_cached": log.was_cached,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        })

    return {
        "summary": {
            "total_executions": total_logs,
            "cache_hits": cache_hits,
            "cache_hit_rate": cache_hit_rate,
            "total_tokens": total_tokens,
            "total_cost_usd": 0.0,
            "avg_latency_ms": avg_latency_ms,
        },
        "agent_stats": agent_stats,
        "recent_logs": recent_logs,
    }


@router.delete("/metrics")
async def clear_agent_metrics(db: AsyncSession = Depends(get_db)):
    """Clear all agent metric logs."""
    await db.execute(delete(AgentMetricLog))
    await db.commit()
    return {"status": "success", "message": "Histórico de métricas limpo com sucesso!"}


RECOMMENDED_FREE_MODELS = [
    {
        "id": "meta-llama/llama-3.3-70b-instruct:free",
        "name": "Llama 3.3 70B Instruct (Meta - Free)",
        "provider": "Meta",
        "description": "Excelente raciocínio, interpretação complexa de consultas e análise de dados.",
        "is_free": True,
    },
    {
        "id": "qwen/qwen-2.5-72b-instruct:free",
        "name": "Qwen 2.5 72B Instruct (Alibaba - Free)",
        "provider": "Qwen",
        "description": "Alta precisão no raciocínio estruturado, extração de tabelas e geração de dicionários.",
        "is_free": True,
    },
    {
        "id": "google/gemini-2.0-flash-exp:free",
        "name": "Gemini 2.0 Flash (Google - Free)",
        "provider": "Google",
        "description": "Ultrarrápido, excelente para geração de resumos, observações e insights.",
        "is_free": True,
    },
    {
        "id": "deepseek/deepseek-r1:free",
        "name": "DeepSeek R1 (DeepSeek - Free)",
        "provider": "DeepSeek",
        "description": "Modelo avançado de raciocínio profundo (Chain-of-Thought) para lógicas complexas.",
        "is_free": True,
    },
    {
        "id": "mistralai/mistral-small-24b-instruct-2501:free",
        "name": "Mistral Small 24B (Mistral - Free)",
        "provider": "Mistral",
        "description": "Leve, rápido e conciso para tarefas diretas.",
        "is_free": True,
    },
]

DEFAULT_AGENT_MODELS = {
    "QueryInterpretationAgent": "meta-llama/llama-3.3-70b-instruct:free",
    "DataUnderstandingAgent": "qwen/qwen-2.5-72b-instruct:free",
    "DictionaryGeneratorAgent": "qwen/qwen-2.5-72b-instruct:free",
    "InsightAgent": "google/gemini-2.0-flash-exp:free",
}

SYSTEM_AGENTS = [
    {
        "id": "QueryInterpretationAgent",
        "name": "Query Interpretation Agent",
        "description": "Traduz a pergunta do utilizador em linguagem natural numa intenção de análise estruturada (métricas, agrupamentos, filtros).",
    },
    {
        "id": "DataUnderstandingAgent",
        "name": "Data Understanding Agent",
        "description": "Mapeia as colunas, tipos e amostras dos dados e lê o Data Dictionary.",
    },
    {
        "id": "DictionaryGeneratorAgent",
        "name": "Dictionary Generator Agent",
        "description": "Sintetiza um Dicionário de Dados com descrições semânticas quando o dataset não possui dicionário original.",
    },
    {
        "id": "InsightAgent",
        "name": "Insight Agent",
        "description": "Gera 2-3 observações automáticas e acionáveis em português a partir dos resultados da análise.",
    },
]


class AgentSettingSchema(BaseModel):
    agent_name: str
    model_name: str
    temperature: float = 0.0
    max_tokens: int = 512


class AgentSettingsUpdate(BaseModel):
    settings: List[AgentSettingSchema]


@router.get("/agents")
async def get_agent_settings(db: AsyncSession = Depends(get_db)):
    """Return available free models, agent list and current model assignments."""
    result = await db.execute(select(AgentModelSetting))
    db_settings = result.scalars().all()
    setting_map = {s.agent_name: s for s in db_settings}

    result_agents = []
    for ag in SYSTEM_AGENTS:
        ag_id = ag["id"]
        if ag_id in setting_map:
            current_setting = setting_map[ag_id]
            model_name = current_setting.model_name
            temp = current_setting.temperature
            max_tok = current_setting.max_tokens
        else:
            model_name = DEFAULT_AGENT_MODELS.get(ag_id, get_settings().openrouter_model)
            temp = 0.0 if ag_id != "InsightAgent" else 0.3
            max_tok = 512 if ag_id != "InsightAgent" else 400

        result_agents.append({
            "id": ag_id,
            "name": ag["name"],
            "description": ag["description"],
            "model_name": model_name,
            "temperature": temp,
            "max_tokens": max_tok,
        })

    return {
        "agents": result_agents,
        "available_models": RECOMMENDED_FREE_MODELS,
    }


@router.post("/agents")
async def update_agent_settings(payload: AgentSettingsUpdate, db: AsyncSession = Depends(get_db)):
    """Save agent model configurations to database."""
    for item in payload.settings:
        res = await db.execute(select(AgentModelSetting).where(AgentModelSetting.agent_name == item.agent_name))
        setting = res.scalar_one_or_none()
        if setting:
            setting.model_name = item.model_name
            setting.temperature = item.temperature
            setting.max_tokens = item.max_tokens
        else:
            new_setting = AgentModelSetting(
                agent_name=item.agent_name,
                model_name=item.model_name,
                temperature=item.temperature,
                max_tokens=item.max_tokens,
            )
            db.add(new_setting)

    await db.commit()
    return {"status": "success", "message": "Configurações de modelos salvas com sucesso!"}


def get_agent_model_config(db, agent_name: str) -> dict:
    """Helper used by agents (running in thread workers) with a sync SessionLocal."""
    setting = db.query(AgentModelSetting).filter(AgentModelSetting.agent_name == agent_name).first()
    if setting:
        return {
            "model_name": setting.model_name,
            "temperature": setting.temperature,
            "max_tokens": setting.max_tokens,
        }
    default_model = DEFAULT_AGENT_MODELS.get(agent_name, get_settings().openrouter_model)
    return {
        "model_name": default_model,
        "temperature": 0.0 if agent_name != "InsightAgent" else 0.3,
        "max_tokens": 512 if agent_name != "InsightAgent" else 400,
    }
