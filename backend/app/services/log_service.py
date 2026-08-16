"""Structured system logging service.

Persistence layer for the platform's observability: every significant event,
failed operation and unhandled exception is written to the ``system_logs``
table so the application can be audited and corrected based on real evidence.

Two entry points are provided:
- :func:`log` — synchronous; safe to call from CPU worker threads (agents).
- :func:`log_async` — asynchronous wrapper; for use inside FastAPI routers.

Logging is best-effort: a failure while logging must never break the app.
"""
from __future__ import annotations

import asyncio
import traceback as tb
from typing import Any, Optional

from app.database import SessionLocal
from app.models import SystemLog

# Valid log levels (ordered by severity)
LEVELS = ("SUCCESS", "INFO", "WARNING", "ERROR", "CRITICAL")


def _normalize_level(level: str) -> str:
    level = (level or "INFO").upper()
    return level if level in LEVELS else "INFO"


def log(
    level: str = "INFO",
    source: str = "",
    message: str = "",
    details: Optional[dict[str, Any]] = None,
    traceback: Optional[str] = None,
    http_method: Optional[str] = None,
    http_path: Optional[str] = None,
    status_code: Optional[int] = None,
    user_id: Optional[int] = None,
) -> Optional[SystemLog]:
    """Persist a system log entry using the sync session (thread-safe)."""
    try:
        db = SessionLocal()
        try:
            entry = SystemLog(
                level=_normalize_level(level),
                source=(source or "system")[:255],
                message=str(message)[:4000],
                details=json_dumps(details),
                traceback=traceback,
                http_method=(http_method.upper() if http_method else None),
                http_path=(http_path or None)[:512] if http_path else None,
                status_code=status_code,
                user_id=user_id,
            )
            db.add(entry)
            db.commit()
            return entry
        finally:
            db.close()
    except Exception:
        # Logging must never break the application flow
        return None


async def log_async(
    level: str = "INFO",
    source: str = "",
    message: str = "",
    details: Optional[dict[str, Any]] = None,
    traceback: Optional[str] = None,
    http_method: Optional[str] = None,
    http_path: Optional[str] = None,
    status_code: Optional[int] = None,
    user_id: Optional[int] = None,
) -> Optional[SystemLog]:
    """Async variant of :func:`log` — safe to await inside FastAPI handlers."""
    return await asyncio.to_thread(
        log, level, source, message, details, traceback,
        http_method, http_path, status_code, user_id,
    )


def log_exception(
    exc: BaseException,
    source: str = "",
    message: Optional[str] = None,
    level: str = "ERROR",
    details: Optional[dict[str, Any]] = None,
    **kwargs: Any,
) -> Optional[SystemLog]:
    """Capture an exception, formatting its traceback for later inspection."""
    return log(
        level=level,
        source=source,
        message=message or f"{type(exc).__name__}: {exc}",
        details=details,
        traceback=tb.format_exc(),
        **kwargs,
    )


async def log_exception_async(
    exc: BaseException,
    source: str = "",
    message: Optional[str] = None,
    level: str = "ERROR",
    details: Optional[dict[str, Any]] = None,
    **kwargs: Any,
) -> Optional[SystemLog]:
    """Async variant of :func:`log_exception` for FastAPI handlers."""
    return await asyncio.to_thread(
        log_exception, exc, source, message, level, details,
        **kwargs,
    )


def json_dumps(details: Optional[dict[str, Any]]) -> Optional[str]:
    """Serialize a context dict, tolerating non-serializable values."""
    if details is None:
        return None
    try:
        import json
        return json.dumps(details, ensure_ascii=False, default=str)
    except Exception:
        return str(details)