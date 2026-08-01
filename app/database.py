"""
Async SQLAlchemy 2.x database setup.

For local development without Docker/Postgres, set DATABASE_URL to a sqlite+aiosqlite
URL in your .env file. For "real" usage, point it at Postgres via asyncpg.

Examples:
    DATABASE_URL=sqlite+aiosqlite:///./vendorsync.db
    DATABASE_URL=postgresql+asyncpg://vendorsync:vendorsync@localhost:5432/vendorsync
"""
import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./vendorsync.db")

engine = create_async_engine(DATABASE_URL, echo=False, future=True)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    """FastAPI dependency that yields an async DB session per request."""
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    """Create all tables. Call this once at startup (fine for a small project;
    in a production system you'd use Alembic migrations instead)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
