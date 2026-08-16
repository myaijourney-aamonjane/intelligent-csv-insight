"""Chat router – handles natural language queries via CrewAI, with SSE streaming."""
from __future__ import annotations

import asyncio
import json
import time

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas import ChatRequest
from app.repositories import (
    SQLiteSessionRepository,
    SQLiteMessageRepository,
    SQLiteHistoryRepository,
    SQLiteDatasetRepository,
)
from app.agents.crew import run_query_crew
from app.services.log_service import log_async

router = APIRouter(prefix="/api/chat", tags=["chat"])


async def event_stream(request: ChatRequest, db: AsyncSession):
    """SSE generator that yields CrewAI response chunks."""
    session_repo = SQLiteSessionRepository(db)
    msg_repo = SQLiteMessageRepository(db)
    history_repo = SQLiteHistoryRepository(db)
    dataset_repo = SQLiteDatasetRepository(db)

    session = await session_repo.get_by_id(request.session_id)
    if not session:
        yield f"data: {json.dumps({'error': 'Sessão não encontrada.'})}\n\n"
        return

    dataset = await dataset_repo.get_by_id(session.dataset_id)
    if not dataset:
        yield f"data: {json.dumps({'error': 'Dataset não encontrado.'})}\n\n"
        return

    # Persist user message
    await msg_repo.add(request.session_id, "user", request.question)
    await db.commit()

    yield f"data: {json.dumps({'status': 'processing', 'message': 'Agentes a processar...'})}\n\n"

    start = time.time()
    try:
        # Prior user questions in this session → avoid repeating follow-up questions
        prior_msgs = await msg_repo.list_by_session(request.session_id)
        asked_questions = [
            m.content
            for m in prior_msgs
            if m.role == "user" and m.content.strip() != request.question.strip()
        ][-20:]

        # Incremental progress: the crew reports each pipeline stage via a queue,
        # and this generator yields a SSE "step" event per stage while it runs.
        progress_queue: asyncio.Queue = asyncio.Queue()

        async def on_step(stage: str, message: str) -> None:
            await progress_queue.put({"status": "step", "step": stage, "message": message})

        task = asyncio.create_task(
            run_query_crew(
                question=request.question,
                dataset=dataset,
                asked_questions=asked_questions,
                progress_cb=on_step,
            )
        )

        while True:
            done, _ = await asyncio.wait({task}, timeout=0.05, return_when=asyncio.FIRST_COMPLETED)
            while not progress_queue.empty():
                yield f"data: {json.dumps(progress_queue.get_nowait(), ensure_ascii=False)}\n\n"
            if task in done:
                break

        result = task.result()
        duration_ms = (time.time() - start) * 1000

        content = result.get("content", "")
        response_type = result.get("response_type", "text")
        chart_data_str = json.dumps(result.get("chart_data")) if result.get("chart_data") else None
        insights = result.get("insights", [])
        insights_str = json.dumps(insights, ensure_ascii=False) if insights else None

        # Persist assistant message
        assistant_msg = await msg_repo.add(
            request.session_id,
            "assistant",
            content,
            response_type,
            chart_data_str,
            insights_str,
        )
        await history_repo.add(
            request.session_id,
            request.question,
            content[:300],
            response_type,
            duration_ms,
        )
        await db.commit()

        await log_async(
            "SUCCESS",
            "chat.event_stream",
            f"Consulta concluída na sessão {request.session_id} ({response_type}, {round(duration_ms, 1)} ms).",
            details={"session_id": request.session_id, "dataset_id": session.dataset_id, "duration_ms": round(duration_ms, 1)},
        )

        payload = {
            "status": "done",
            "message_id": assistant_msg.id,
            "content": content,
            "response_type": response_type,
            "chart_data": result.get("chart_data"),
            "insights": insights,
            "duration_ms": round(duration_ms, 1),
        }
        yield f"data: {json.dumps(payload)}\n\n"

    except Exception as exc:
        await log_async(
            "CRITICAL",
            "chat.event_stream",
            f"Falha na consulta da sessão {request.session_id}: {exc}",
            details={"session_id": request.session_id, "dataset_id": session.dataset_id},
            http_method="POST",
            http_path="/api/chat/stream",
            status_code=500,
        )
        yield f"data: {json.dumps({'error': str(exc)})}\n\n"


@router.post("/stream")
async def chat_stream(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    return StreamingResponse(
        event_stream(request, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/sessions/{session_id}/export/pdf")
async def export_session_pdf(session_id: int, db: AsyncSession = Depends(get_db)):
    """Export executive PDF report for a specific chat query session."""
    from fastapi.responses import Response
    from app.services.pdf_generator import generate_session_pdf_report

    session_repo = SQLiteSessionRepository(db)
    msg_repo = SQLiteMessageRepository(db)
    dataset_repo = SQLiteDatasetRepository(db)

    session = await session_repo.get_by_id(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Sessão não encontrada.")

    dataset = await dataset_repo.get_by_id(session.dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset não encontrado.")

    messages = await msg_repo.list_by_session(session_id)

    pdf_bytes = generate_session_pdf_report(session, dataset, messages)
    headers = {"Content-Disposition": f'attachment; filename="{dataset.name}_Consulta_{session_id}.pdf"'}
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers=headers,
    )

