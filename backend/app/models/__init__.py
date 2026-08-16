"""SQLAlchemy ORM models for CSV Insight AI."""
from __future__ import annotations

import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean
)
from sqlalchemy.orm import relationship
from app.database import Base


def _now():
    return datetime.datetime.utcnow()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_now)

    workspaces = relationship("Workspace", back_populates="owner", cascade="all, delete-orphan")


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, default="")
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=_now)

    owner = relationship("User", back_populates="workspaces")
    datasets = relationship("Dataset", back_populates="workspace", cascade="all, delete-orphan")


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    storage_path = Column(String(512), nullable=False)
    row_count = Column(Integer, default=0)
    col_count = Column(Integer, default=0)
    file_size_bytes = Column(Integer, default=0)
    csv_files = Column(Text, default="")          # JSON list of CSV filenames
    metadata_json = Column(Text, default="{}")    # column descriptions from Data Dictionary
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)

    workspace = relationship("Workspace", back_populates="datasets")
    sessions = relationship("ChatSession", back_populates="dataset", cascade="all, delete-orphan")



class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), default="Nova Consulta")
    created_at = Column(DateTime, default=_now)

    dataset = relationship("Dataset", back_populates="sessions")
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")
    history = relationship("QueryHistory", back_populates="session", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(10), nullable=False)          # "user" | "assistant"
    content = Column(Text, nullable=False)
    response_type = Column(String(20), default="text") # "text"|"table"|"chart"|"kpi"
    chart_data = Column(Text, default=None)            # JSON chart payload if applicable
    insights = Column(Text, default=None)              # JSON insight blocks if applicable
    created_at = Column(DateTime, default=_now)

    session = relationship("ChatSession", back_populates="messages")


class QueryHistory(Base):
    __tablename__ = "query_history"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    question = Column(Text, nullable=False)
    answer_summary = Column(Text, default="")
    response_type = Column(String(20), default="text")
    duration_ms = Column(Float, default=0.0)
    created_at = Column(DateTime, default=_now)

    session = relationship("ChatSession", back_populates="history")


class AgentModelSetting(Base):
    __tablename__ = "agent_model_settings"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), unique=True, nullable=False, index=True)
    model_name = Column(String(255), nullable=False)
    temperature = Column(Float, default=0.0)
    max_tokens = Column(Integer, default=512)
    updated_at = Column(DateTime, default=_now, onupdate=_now)


class AgentMetricLog(Base):
    __tablename__ = "agent_metric_logs"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), nullable=False, index=True)  # e.g., QueryInterpretationAgent, DataAnalysisAgent, etc.
    duration_ms = Column(Float, default=0.0)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    estimated_cost_usd = Column(Float, default=0.0)
    was_cached = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_now, index=True)


class QueryCache(Base):
    """Persistent query response cache (SQLite) — survives server restarts.

    Stores the full structured response of a query keyed by a SHA-256 of
    `dataset_id + question`, reducing repeated LLM calls and costs.
    """
    __tablename__ = "query_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(64), unique=True, nullable=False, index=True)
    dataset_id = Column(Integer, nullable=False, index=True)
    question = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    response_type = Column(String(20), default="text")
    chart_data = Column(Text, default=None)     # JSON
    table_data = Column(Text, default=None)     # JSON
    insights = Column(Text, default=None)       # JSON
    created_at = Column(DateTime, default=_now, index=True)


class SystemLog(Base):
    """Structured runtime log of the platform (SUCCESS / INFO / WARNING / ERROR / CRITICAL).

    Framework for observability and continuous improvement: every significant
    event, failed operation, and unhandled exception is persisted here so the
    application can be inspected and corrected based on real evidence.
    """
    __tablename__ = "system_logs"

    id = Column(Integer, primary_key=True, index=True)
    level = Column(String(10), nullable=False, default="INFO", index=True)   # SUCCESS | INFO | WARNING | ERROR | CRITICAL
    source = Column(String(255), default="", index=True)                     # module/component emitting the event
    message = Column(Text, nullable=False)
    details = Column(Text, default=None)                                     # optional JSON payload (context)
    traceback = Column(Text, default=None)                                   # full Python traceback for errors
    http_method = Column(String(10), default=None)
    http_path = Column(String(512), default=None)
    status_code = Column(Integer, default=None)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=_now, index=True)


