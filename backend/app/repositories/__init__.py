"""Repository pattern – abstract data access for datasets and sessions."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.models import Dataset, ChatSession, Message, QueryHistory
from app.schemas import DatasetCreate, SessionCreate


# ─── Dataset Repository ───────────────────────────────────────────────────────

class IDatasetRepository(ABC):
    @abstractmethod
    async def create(self, data: DatasetCreate) -> Dataset: ...
    @abstractmethod
    async def get_by_id(self, dataset_id: int) -> Optional[Dataset]: ...
    @abstractmethod
    async def list_all(self) -> list[Dataset]: ...
    @abstractmethod
    async def delete(self, dataset_id: int) -> bool: ...
    @abstractmethod
    async def update_metadata(self, dataset_id: int, metadata_json: str, row_count: int, col_count: int) -> None: ...


class SQLiteDatasetRepository(IDatasetRepository):
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: DatasetCreate) -> Dataset:
        dataset = Dataset(**data.model_dump())
        self.db.add(dataset)
        await self.db.flush()
        await self.db.refresh(dataset)
        return dataset

    async def get_by_id(self, dataset_id: int) -> Optional[Dataset]:
        result = await self.db.execute(select(Dataset).where(Dataset.id == dataset_id))
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Dataset]:
        result = await self.db.execute(select(Dataset).order_by(Dataset.created_at.desc()))
        return list(result.scalars().all())

    async def delete(self, dataset_id: int) -> bool:
        result = await self.db.execute(delete(Dataset).where(Dataset.id == dataset_id))
        return result.rowcount > 0

    async def update_metadata(self, dataset_id: int, metadata_json: str, row_count: int, col_count: int) -> None:
        dataset = await self.get_by_id(dataset_id)
        if dataset:
            dataset.metadata_json = metadata_json
            dataset.row_count = row_count
            dataset.col_count = col_count
            await self.db.flush()


# ─── Session Repository ───────────────────────────────────────────────────────

class ISessionRepository(ABC):
    @abstractmethod
    async def create(self, data: SessionCreate) -> ChatSession: ...
    @abstractmethod
    async def get_by_id(self, session_id: int) -> Optional[ChatSession]: ...
    @abstractmethod
    async def list_by_dataset(self, dataset_id: int) -> list[ChatSession]: ...


class SQLiteSessionRepository(ISessionRepository):
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: SessionCreate) -> ChatSession:
        session = ChatSession(**data.model_dump())
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)
        return session

    async def get_by_id(self, session_id: int) -> Optional[ChatSession]:
        result = await self.db.execute(
            select(ChatSession).where(ChatSession.id == session_id)
        )
        return result.scalar_one_or_none()

    async def list_by_dataset(self, dataset_id: int) -> list[ChatSession]:
        result = await self.db.execute(
            select(ChatSession)
            .where(ChatSession.dataset_id == dataset_id)
            .order_by(ChatSession.created_at.desc())
        )
        return list(result.scalars().all())


# ─── Message Repository ───────────────────────────────────────────────────────

class SQLiteMessageRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def add(self, session_id: int, role: str, content: str,
                  response_type: str = "text", chart_data: str | None = None,
                  insights: str | None = None) -> Message:
        msg = Message(session_id=session_id, role=role, content=content,
                      response_type=response_type, chart_data=chart_data,
                      insights=insights)
        self.db.add(msg)
        await self.db.flush()
        await self.db.refresh(msg)
        return msg

    async def list_by_session(self, session_id: int) -> list[Message]:
        result = await self.db.execute(
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.created_at.asc())
        )
        return list(result.scalars().all())


# ─── History Repository ───────────────────────────────────────────────────────

class SQLiteHistoryRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def add(self, session_id: int, question: str, answer_summary: str,
                  response_type: str, duration_ms: float) -> QueryHistory:
        entry = QueryHistory(
            session_id=session_id,
            question=question,
            answer_summary=answer_summary,
            response_type=response_type,
            duration_ms=duration_ms,
        )
        self.db.add(entry)
        await self.db.flush()
        await self.db.refresh(entry)
        return entry

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[QueryHistory]:
        result = await self.db.execute(
            select(QueryHistory)
            .order_by(QueryHistory.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def delete(self, history_id: int) -> bool:
        result = await self.db.execute(
            delete(QueryHistory).where(QueryHistory.id == history_id)
        )
        return result.rowcount > 0
