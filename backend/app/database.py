from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.config import get_settings

settings = get_settings()

# Async Engine (for FastAPI async routers)
engine = create_async_engine(
    settings.database_url,
    echo=False,
    future=True,
)

AsyncSessionFactory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Sync Engine (for CPU worker threads & agents running via asyncio.to_thread)
sync_db_url = settings.database_url.replace("sqlite+aiosqlite:///", "sqlite:///")
sync_engine = create_engine(sync_db_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def _ensure_column(conn, table: str, column: str, ddl: str):
    """Lightweight migration: add a column to an existing SQLite table if missing."""
    result = await conn.execute(text(f"PRAGMA table_info({table})"))
    existing = {row[1] for row in result.fetchall()}
    if column not in existing:
        await conn.execute(text(ddl))


async def create_tables():
    """Create all tables on startup."""
    import app.models  # noqa: F401 – ensure models are registered
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Migrations for pre-existing databases
        await _ensure_column(
            conn,
            "messages",
            "insights",
            "ALTER TABLE messages ADD COLUMN insights TEXT",
        )
