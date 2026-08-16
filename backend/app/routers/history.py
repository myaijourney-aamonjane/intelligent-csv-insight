"""History router – query history CRUD."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas import HistoryOut
from app.repositories import SQLiteHistoryRepository

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=list[HistoryOut])
async def list_history(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    repo = SQLiteHistoryRepository(db)
    return await repo.list_all(limit=limit, offset=offset)


@router.delete("/{history_id}")
async def delete_history(history_id: int, db: AsyncSession = Depends(get_db)):
    repo = SQLiteHistoryRepository(db)
    deleted = await repo.delete(history_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Registo não encontrado.")
    return {"message": "Registo eliminado com sucesso."}
