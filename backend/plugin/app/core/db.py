from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Any

from sqlalchemy import MetaData, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


def _schema_name() -> str | None:
    # Evaluated at engine/model init; keep simple and explicit.
    try:
        schema = get_settings().db_schema.strip()
    except Exception:
        schema = "legal_platform"
    return schema or None


NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(schema=_schema_name(), naming_convention=NAMING_CONVENTION)


@lru_cache(maxsize=1)
def get_engine() -> AsyncEngine:
    settings = get_settings()
    connect_args: dict[str, Any] = {}
    schema = settings.db_schema.strip()
    if schema:
        # asyncpg uses server_settings for search_path; psycopg uses options.
        connect_args["server_settings"] = {"search_path": f"{schema},public"}
    return create_async_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


@lru_cache(maxsize=1)
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False, class_=AsyncSession)


# Backwards-compatible module attributes (lazy proxies would be nicer; keep simple).
class _LazyEngine:
    def __getattr__(self, name):
        return getattr(get_engine(), name)

    async def dispose(self):
        get_engine.cache_clear()
        get_sessionmaker.cache_clear()
        await get_engine().dispose()


class _LazySessionLocal:
    def __call__(self, *args, **kwargs):
        return get_sessionmaker()(*args, **kwargs)

    def __getattr__(self, name):
        return getattr(get_sessionmaker(), name)


engine = _LazyEngine()
SessionLocal = _LazySessionLocal()


async def get_db() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        yield session


@asynccontextmanager
async def matter_session(session: AsyncSession, matter_id: str) -> AsyncIterator[AsyncSession]:
    """Bind matter context for RLS-protected queries within a transaction."""
    async with session.begin():
        await session.execute(
            text("SELECT set_config('app.matter_id', :matter_id, true)"),
            {"matter_id": matter_id},
        )
        yield session

