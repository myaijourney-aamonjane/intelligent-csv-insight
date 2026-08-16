"""FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import create_tables
from app.services.log_service import log_async, log_exception_async
from app.routers import (
    upload, datasets, sessions, chat, history,
    settings as settings_router, auth, workspaces, logs,
    agent_status,
)

settings = get_settings()



@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await create_tables()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    yield
    # Shutdown (nothing needed)


app = FastAPI(
    title="CSV Insight AI",
    description="Plataforma inteligente de análise de ficheiros CSV com agentes de IA.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static uploads directory for file access
uploads_dir = Path(settings.upload_dir)
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

# Include routers
app.include_router(upload.router)
app.include_router(datasets.router)
app.include_router(sessions.router)
app.include_router(chat.router)
app.include_router(history.router)
app.include_router(settings_router.router)
app.include_router(auth.router)
app.include_router(workspaces.router)
app.include_router(logs.router)
app.include_router(agent_status.router)


# ─── Observability: structured logging of requests & unhandled errors ─────────
@app.middleware("http")
async def http_logging_middleware(request: Request, call_next):
    """Record every HTTP response >= 400 into system_logs (evidence for fixes)."""
    response = await call_next(request)
    status = response.status_code
    if 400 <= status < 500:
        await log_async(
            level="WARNING",
            source="http",
            message=f"Pedido com resposta {status}: {request.method} {request.url.path}",
            http_method=request.method,
            http_path=request.url.path,
            status_code=status,
        )
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Persist any unhandled exception with full traceback, then return a clean 500."""
    await log_exception_async(
        exc,
        source="unhandled_exception",
        message=f"Falha não tratada em {request.method} {request.url.path}",
        level="CRITICAL",
        details={"method": request.method, "path": request.url.path},
        http_method=request.method,
        http_path=request.url.path,
        status_code=500,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Ocorreu um erro interno do servidor. Consulte os Logs do Sistema para detalhes."},
    )



@app.get("/")
async def root():
    return {"message": "CSV Insight AI API", "version": "1.0.0", "status": "online"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
