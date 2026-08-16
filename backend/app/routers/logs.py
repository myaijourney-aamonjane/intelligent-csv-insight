"""Logs router – consult and act on the system's structured log/error history.

Exposes the ``system_logs`` table so the platform can be audited, correlated
with agent metrics, and improved based on observed failure evidence.
"""
from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, delete, func, or_, case
from datetime import date as date_type
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import SystemLog
from app.services.log_service import log_async

router = APIRouter(prefix="/api/logs", tags=["logs"])

# ─── Improvement suggestions ────────────────────────────────────────────────
# (pattern, recommendation). Screened against message + source for top errors.
RECOMMENDATIONS = [
    ("no such column", "Schema desatualizado: crie as colunas em falta ou migre a base de dados (ex.: ALTER TABLE / Alembic)."),
    ("database is locked", "Conflito de escrita em SQLite: reduza contenções, use pool timeout ou journal WAL."),
    ("table .* has no column", "Schema desatualizado: sincronize os models SQLAlchemy com a base de dados existente."),
    ("NoneType", "Valor ausente (None) inesperado: valide o retorno antes de aceder a atributos do objeto."),
    ("FileNotFoundError", "Ficheiro referenciado já não existe: verifique o storage_path e a pasta 'uploads'."),
    ("timeout", "Operação excedeu o tempo limite: aumente o timeout ou otimize a tarefa (cache / paralelismo)."),
    ("too large", "Ficheiro acima do limite configurado: aumente max_upload_size_mb ou solicite datasets mais pequenos."),
    ("memory", "Consumo excessivo de memória: reduza amostras (nrows) ou processe em batch."),
    ("permission denied", "Sem permissões no ficheiro/pasta: verifique as permissões do sistema de ficheiros."),
    ("not a zip", "Ficheiro inválido: confirme que o upload contém um ZIP válido."),
    ("token", "Falha na autenticação/token LLM: valide a OPENROUTER_API_KEY."),
    ("Unauthorized", "Credenciais inválidas ou token expirado: verifique a sessão do utilizador."),
    ("error", "Erro não classificado: consulte o traceback associado para diagnosticar e corrigir."),
]


def _recommendation_for(message: str, source: str) -> str:
    import re
    haystack = f"{source} {message}"
    for pattern, rec in RECOMMENDATIONS:
        if re.search(pattern, haystack, re.IGNORECASE):
            return rec
    return "Erro não classificado: consulte o traceback associado para diagnosticar e corrigir."


@router.get("")
async def list_logs(
    level: Optional[str] = Query(None, description="Filtrar por nível (SUCCESS|INFO|WARNING|ERROR|CRITICAL)"),
    source: Optional[str] = Query(None, description="Filtrar por componente de origem"),
    q: Optional[str] = Query(None, description="Pesquisa livre em mensagem/traceback"),
    date_from: Optional[date_type] = Query(None, alias="from", description="Data de início (YYYY-MM-DD)"),
    date_to: Optional[date_type] = Query(None, alias="to", description="Data de fim (YYYY-MM-DD)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    if level:
        filters.append(SystemLog.level == level.upper())
    if source:
        filters.append(SystemLog.source.ilike(f"%{source}%"))
    if q:
        filters.append(or_(SystemLog.message.ilike(f"%{q}%"), SystemLog.traceback.ilike(f"%{q}%")))
    if date_from:
        filters.append(func.date(SystemLog.created_at) >= date_from)
    if date_to:
        filters.append(func.date(SystemLog.created_at) <= date_to)

    total = (await db.execute(
        select(func.count(SystemLog.id)).where(*filters)
    )).scalar_one_or_none() or 0

    stmt = select(SystemLog).where(*filters)
    stmt = stmt.order_by(SystemLog.created_at.desc()).limit(page_size).offset((page - 1) * page_size)
    result = await db.execute(stmt)

    return {
        "items": [serialize_log(l) for l in result.scalars().all()],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


@router.get("/summary")
async def logs_summary(db: AsyncSession = Depends(get_db)):
    """Aggregated KPI overview: totals, last-24h breakdown, error rate and 7-day trend."""
    total = (await db.execute(select(func.count(SystemLog.id)))).scalar_one_or_none() or 0

    by_level_raw = await db.execute(
        select(SystemLog.level, func.count(SystemLog.id)).group_by(SystemLog.level)
    )
    by_level = {level: count for level, count in by_level_raw.all()}

    last_24h_filter = SystemLog.created_at >= func.datetime("now", "-1 day")
    total_24h = (await db.execute(
        select(func.count(SystemLog.id)).where(last_24h_filter)
    )).scalar_one_or_none() or 0
    errors_24h = (await db.execute(
        select(func.count(SystemLog.id)).where(last_24h_filter, SystemLog.level.in_(["ERROR", "CRITICAL"]))
    )).scalar_one_or_none() or 0
    warnings_24h = (await db.execute(
        select(func.count(SystemLog.id)).where(last_24h_filter, SystemLog.level == "WARNING")
    )).scalar_one_or_none() or 0
    success_24h = (await db.execute(
        select(func.count(SystemLog.id)).where(last_24h_filter, SystemLog.level == "SUCCESS")
    )).scalar_one_or_none() or 0

    # 7-day daily trend
    trend_raw = await db.execute(
        select(
            func.date(SystemLog.created_at).label("day"),
            func.sum(case_success()).label("c_success"),
            func.sum(case_info()).label("c_info"),
            func.sum(case_warning()).label("c_warning"),
            func.sum(case_error()).label("c_error"),
            func.sum(case_critical()).label("c_critical"),
        )
        .where(SystemLog.created_at >= func.date("now", "-7 day"))
        .group_by(func.date(SystemLog.created_at))
        .order_by(func.date(SystemLog.created_at))
    )
    daily = {}
    for day, c_success, c_info, c_warn, c_err, c_crit in trend_raw.all():
        daily[str(day)] = {
            "SUCCESS": c_success or 0,
            "INFO": c_info or 0,
            "WARNING": c_warn or 0,
            "ERROR": c_err or 0,
            "CRITICAL": c_crit or 0,
        }

    return {
        "total": total,
        "by_level": {"SUCCESS": by_level.get("SUCCESS", 0), "INFO": by_level.get("INFO", 0),
                     "WARNING": by_level.get("WARNING", 0), "ERROR": by_level.get("ERROR", 0),
                     "CRITICAL": by_level.get("CRITICAL", 0)},
        "last_24h": {
            "total_events": total_24h,
            "errors": errors_24h,
            "warnings": warnings_24h,
            "success": success_24h,
            "error_rate": round((errors_24h / total_24h) * 100, 2) if total_24h else 0.0,
        },
        "daily_trend": daily,
    }


@router.get("/insights")
async def logs_insights(db: AsyncSession = Depends(get_db)):
    """Most frequent errors grouped by source + actionable improvement suggestions."""
    result = await db.execute(
        select(
            SystemLog.source,
            SystemLog.level,
            func.count(SystemLog.id).label("count"),
            func.max(SystemLog.created_at).label("last_at"),
        )
        .where(SystemLog.level.in_(["ERROR", "CRITICAL"]))
        .group_by(SystemLog.source, SystemLog.level)
        .order_by(func.count(SystemLog.id).desc())
    )
    rows = result.all()

    # Latest representative message per source
    latest_msg = {}
    for source in {r.source for r in rows}:
        msg_res = await db.execute(
            select(SystemLog.message)
            .where(SystemLog.source == source)
            .order_by(SystemLog.created_at.desc())
            .limit(1)
        )
        latest_msg[source] = msg_res.scalar_one_or_none() or ""

    items = []
    for source, level, count, last_at in rows:
        message = latest_msg.get(source, "")
        items.append({
            "source": source,
            "level": level,
            "count": count,
            "last_message": message[:400],
            "last_at": last_at.isoformat() if last_at else None,
            "recommendation": _recommendation_for(message, source),
        })

    return {"top_insights": items}


@router.get("/{log_id}")
async def get_log(log_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SystemLog).where(SystemLog.id == log_id))
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Registo não encontrado.")
    return serialize_log(entry)


@router.delete("")
async def clear_logs(
    level: Optional[str] = Query(None, description="Limpar apenas um nível (ex.: INFO)"),
    date_from: Optional[date_type] = Query(None, alias="from", description="Data de início (YYYY-MM-DD)"),
    date_to: Optional[date_type] = Query(None, alias="to", description="Data de fim (YYYY-MM-DD)"),
    db: AsyncSession = Depends(get_db),
):
    """Clear log history (optionally filtered by level and/or date range)."""
    stmt = delete(SystemLog)
    if level:
        stmt = stmt.where(SystemLog.level == level.upper())
    if date_from:
        stmt = stmt.where(func.date(SystemLog.created_at) >= date_from)
    if date_to:
        stmt = stmt.where(func.date(SystemLog.created_at) <= date_to)
    result = await db.execute(stmt)
    await db.commit()
    await log_async("INFO", "logs.clear_logs", f"Histórico de logs limpo ({result.rowcount} registos removidos).")
    return {"status": "success", "removed": result.rowcount}


def serialize_log(l: SystemLog) -> dict:
    import json
    details = None
    if l.details:
        try:
            details = json.loads(l.details)
        except Exception:
            details = l.details
    return {
        "id": l.id,
        "level": l.level,
        "source": l.source,
        "message": l.message,
        "details": details,
        "traceback": l.traceback,
        "http_method": l.http_method,
        "http_path": l.http_path,
        "status_code": l.status_code,
        "user_id": l.user_id,
        "created_at": l.created_at.isoformat() if l.created_at else None,
    }


def case_success():
    return case((SystemLog.level == "SUCCESS", 1), else_=0)


def case_info():
    return case((SystemLog.level == "INFO", 1), else_=0)


def case_warning():
    return case((SystemLog.level == "WARNING", 1), else_=0)


def case_error():
    return case((SystemLog.level == "ERROR", 1), else_=0)


def case_critical():
    return case((SystemLog.level == "CRITICAL", 1), else_=0)