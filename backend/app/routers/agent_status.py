"""Agent Status router – reports live health of every AI agent (Ligado/Desligado/Disponível/Erro).

Combines three signals:
- API key presence (LLM agents cannot run without OpenRouter credentials).
- Recent executions (``AgentMetricLog``) in the last 24h.
- Recent failures (``SystemLog`` ERROR/CRITICAL) referencing the agent.

Status semantics:
- **online** (Ligado): executed successfully in the last 24h, no recent errors.
- **available** (Disponível): configured and ready, but idle (no execution in the last 24h).
- **error** (Erro): recent failures OR missing API key for LLM agents.
- **offline** (Desligado): no model assigned / cannot run.
"""
from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import AgentMetricLog, SystemLog
from app.routers.settings import DEFAULT_AGENT_MODELS, get_agent_model_config

router = APIRouter(prefix="/api/agents", tags=["agents"])

# Full agent catalog: id, display name, description, whether it needs an LLM.
AGENT_CATALOG = [
    {
        "id": "QueryInterpretationAgent",
        "name": "Query Interpretation Agent",
        "description": "Traduz a pergunta do utilizador numa intenção de análise estruturada.",
        "is_llm": True,
    },
    {
        "id": "DataAnalysisAgent",
        "name": "Data Analysis Agent",
        "description": "Executa a análise dos dados (agregações, filtros, rankings) com base na intenção.",
        "is_llm": True,
    },
    {
        "id": "VisualizationAgent",
        "name": "Visualization Agent",
        "description": "Escolhe e prepara a representação visual dos resultados (tabelas e gráficos).",
        "is_llm": False,
    },
    {
        "id": "InsightAgent",
        "name": "Insight Agent",
        "description": "Gera 2-3 observações automáticas e acionáveis sobre os resultados.",
        "is_llm": True,
    },
    {
        "id": "DataUnderstandingAgent",
        "name": "Data Understanding Agent",
        "description": "Interpreta ou gera o Data Dictionary e constrói os metadados das colunas.",
        "is_llm": False,
    },
    {
        "id": "DictionaryGeneratorAgent",
        "name": "Dictionary Generator Agent",
        "description": "Sintetiza um Dicionário de Dados quando o dataset não possui um original.",
        "is_llm": True,
    },
    {
        "id": "UploadAgent",
        "name": "Upload Agent",
        "description": "Valida e extrai o ZIP, identifica CSVs e o Data Dictionary.",
        "is_llm": False,
    },
]


@router.get("/status")
async def agent_status(db: AsyncSession = Depends(get_db)):
    """Return live status for every agent with model, latency and error evidence."""
    settings = get_settings()
    api_key_configured = bool(settings.openrouter_api_key)

    # Last successful execution per agent (exclude cache hits) in the last 24h
    recent_rows = (await db.execute(
        select(
            AgentMetricLog.agent_name,
            func.count(AgentMetricLog.id),
            func.max(AgentMetricLog.created_at),
            func.avg(AgentMetricLog.duration_ms),
        )
        .where(
            AgentMetricLog.was_cached == False,
            AgentMetricLog.created_at >= func.datetime("now", "-1 day"),
        )
        .group_by(AgentMetricLog.agent_name)
    )).all()
    recent_map = {r.agent_name: r for r in recent_rows}

    # Errors in the last 24h that reference each agent (message/source/traceback)
    error_rows = (await db.execute(
        select(SystemLog)
        .where(
            SystemLog.level.in_(["ERROR", "CRITICAL"]),
            SystemLog.created_at >= func.datetime("now", "-1 day"),
        )
        .order_by(SystemLog.created_at.desc())
    )).scalars().all()

    error_map: dict[str, list[SystemLog]] = {}
    for entry in error_rows:
        haystack = f"{entry.source} {entry.message} {entry.traceback or ''} {entry.details or ''}"
        for agent in AGENT_CATALOG:
            if agent["id"] in haystack:
                error_map.setdefault(agent["id"], []).append(entry)

    result_agents = []
    for agent in AGENT_CATALOG:
        ag_id = agent["id"]
        recent = recent_map.get(ag_id)
        errors = error_map.get(ag_id, [])
        model_name = ""
        try:
            cfg = get_agent_model_config(db, ag_id)
            model_name = cfg.get("model_name", "")
        except Exception:
            model_name = DEFAULT_AGENT_MODELS.get(ag_id, settings.openrouter_model)

        # Determine status
        if agent["is_llm"] and not api_key_configured:
            status, status_label, reason = "error", "Erro", "Chave de API OpenRouter em falta"
        elif errors:
            status, status_label = "error", "Erro"
            reason = f"{len(errors)} erro(s) nas últimas 24h"
        elif recent:
            status, status_label = "online", "Ligado"
            reason = f"Execução recente · {recent[1]} execução(ões) em 24h"
        elif model_name:
            status, status_label = "available", "Disponível"
            reason = "Pronto a usar (sem execuções nas últimas 24h)"
        else:
            status, status_label = "offline", "Desligado"
            reason = "Sem modelo atribuído"

        result_agents.append({
            "id": ag_id,
            "name": agent["name"],
            "description": agent["description"],
            "is_llm": agent["is_llm"],
            "model_name": model_name,
            "status": status,
            "status_label": status_label,
            "reason": reason,
            "last_run_at": recent[2].isoformat() if recent and recent[2] else None,
            "execution_count_24h": recent[1] if recent else 0,
            "avg_duration_ms": round(recent[3], 2) if recent and recent[3] is not None else 0.0,
            "error_count_24h": len(errors),
        })

    return {
        "api_key_configured": api_key_configured,
        "agents": result_agents,
    }
