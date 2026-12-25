from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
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


_ENGINE_CACHE: dict[int, tuple[asyncio.AbstractEventLoop, AsyncEngine]] = {}
_SESSIONMAKER_CACHE: dict[int, async_sessionmaker[AsyncSession]] = {}


def _current_event_loop() -> asyncio.AbstractEventLoop:
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop


def get_engine() -> AsyncEngine:
    loop = _current_event_loop()
    cached = _ENGINE_CACHE.get(id(loop))
    if cached is not None and cached[0] is loop and not loop.is_closed():
        return cached[1]

    # Drop stale entries for closed loops before creating a new engine.
    for loop_id, (cached_loop, _) in list(_ENGINE_CACHE.items()):
        if cached_loop.is_closed():
            _ENGINE_CACHE.pop(loop_id, None)
            _SESSIONMAKER_CACHE.pop(loop_id, None)

    settings = get_settings()
    connect_args: dict[str, Any] = {}
    schema = settings.db_schema.strip()
    if schema:
        # asyncpg uses server_settings for search_path; psycopg uses options.
        connect_args["server_settings"] = {"search_path": f"{schema},public"}
    engine = create_async_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
        connect_args=connect_args,
    )
    _ENGINE_CACHE[id(loop)] = (loop, engine)
    return engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    loop = _current_event_loop()
    sessionmaker = _SESSIONMAKER_CACHE.get(id(loop))
    if sessionmaker is None or id(loop) not in _ENGINE_CACHE or _ENGINE_CACHE[id(loop)][0].is_closed():
        sessionmaker = async_sessionmaker(get_engine(), expire_on_commit=False, class_=AsyncSession)
        _SESSIONMAKER_CACHE[id(loop)] = sessionmaker
    return sessionmaker


# Backwards-compatible module attributes (lazy proxies would be nicer; keep simple).
class _LazyEngine:
    def __getattr__(self, name):
        return getattr(get_engine(), name)

    async def dispose(self):
        for _, engine in list(_ENGINE_CACHE.values()):
            await engine.dispose()
        _ENGINE_CACHE.clear()
        _SESSIONMAKER_CACHE.clear()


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

