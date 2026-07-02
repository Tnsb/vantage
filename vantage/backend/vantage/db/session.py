"""Async engine + session factory + schema bootstrap. Supports §5 persistence.

Uses the configured DATABASE_URL (SQLite by default, Postgres in prod — ADR-0005).
`init_db()` creates tables from the models for local dev; `db/schema.sql` is the Postgres
canonical reference.
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from ..config import settings
from .models import Base

engine = create_async_engine(settings.database_url, future=True)
Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
