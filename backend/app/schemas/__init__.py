"""Pydantic schemas for request/response validation."""
from __future__ import annotations
from pydantic import BaseModel, ConfigDict
import datetime
from typing import Optional, Any


# ─── Dataset ─────────────────────────────────────────────────────────────────

class DatasetBase(BaseModel):
    name: str
    original_filename: str

class DatasetCreate(DatasetBase):
    storage_path: str
    row_count: int = 0
    col_count: int = 0
    file_size_bytes: int = 0
    csv_files: str = "[]"
    metadata_json: str = "{}"

class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    original_filename: str
    storage_path: str
    row_count: int
    col_count: int
    file_size_bytes: int
    csv_files: str
    metadata_json: str
    created_at: datetime.datetime
    updated_at: datetime.datetime


# ─── Chat Session ─────────────────────────────────────────────────────────────

class SessionCreate(BaseModel):
    dataset_id: int
    title: str = "Nova Consulta"

class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    dataset_id: int
    title: str
    created_at: datetime.datetime


# ─── Messages ─────────────────────────────────────────────────────────────────

class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    session_id: int
    role: str
    content: str
    response_type: str
    chart_data: Optional[str] = None
    insights: Optional[str] = None
    created_at: datetime.datetime


# ─── Chat ─────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    session_id: int
    question: str

class ChatResponse(BaseModel):
    message_id: int
    content: str
    response_type: str   # "text" | "table" | "chart" | "kpi"
    chart_data: Optional[Any] = None
    insights: list[dict] = []
    duration_ms: float = 0.0


# ─── Query History ─────────────────────────────────────────────────────────────

class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    session_id: int
    question: str
    answer_summary: str
    response_type: str
    duration_ms: float
    created_at: datetime.datetime


# ─── Upload ───────────────────────────────────────────────────────────────────

class UploadResponse(BaseModel):
    dataset_id: int
    name: str
    csv_files: list[str]
    row_count: int
    col_count: int
    has_data_dictionary: bool
    message: str


# ─── System Logs ───────────────────────────────────────────────────────────────

class SystemLogOut(BaseModel):
    id: int
    level: str
    source: str
    message: str
    details: Optional[Any] = None
    traceback: Optional[str] = None
    http_method: Optional[str] = None
    http_path: Optional[str] = None
    status_code: Optional[int] = None
    user_id: Optional[int] = None
    created_at: Optional[datetime.datetime] = None


class LogSummary(BaseModel):
    total: int
    by_level: dict[str, int]
    last_24h: dict[str, Any]
    daily_trend: dict[str, Any]


class LogInsight(BaseModel):
    source: str
    level: str
    count: int
    last_message: str
    last_at: Optional[str] = None
    recommendation: str


class LogInsightsResponse(BaseModel):
    top_insights: list[LogInsight]
