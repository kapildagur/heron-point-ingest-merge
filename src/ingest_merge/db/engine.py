"""The async engine, the session factory and the database checks."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ingest_merge.db.migrate import sqlalchemy_url
from ingest_merge.domain.errors import DatabaseUnavailableError

if TYPE_CHECKING:
    from ingest_merge.config import Settings

__all__ = ["check_database", "create_database", "verify_database"]

_READINESS_TIMEOUT_SECONDS = 2.0


def create_database(settings: Settings) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    """Build the engine, which owns the pool, and the factory that opens one session per unit."""
    engine = create_async_engine(
        sqlalchemy_url(settings.database_url.get_secret_value()),
        pool_size=settings.db_pool_min_size,
        max_overflow=settings.db_pool_max_size - settings.db_pool_min_size,
        pool_timeout=settings.db_connect_timeout_seconds,
        pool_pre_ping=True,
        connect_args={"connect_timeout": max(1, int(settings.db_connect_timeout_seconds))},
    )
    return engine, async_sessionmaker(engine, expire_on_commit=False)


async def _ping(engine: AsyncEngine) -> None:
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))


async def verify_database(engine: AsyncEngine, timeout_seconds: float) -> None:
    """Open one connection at start-up, or raise `DatabaseUnavailableError`."""
    try:
        async with asyncio.timeout(timeout_seconds):
            await _ping(engine)
    except (SQLAlchemyError, OSError, TimeoutError) as error:
        message = f"Database did not accept a connection within {timeout_seconds}s"
        raise DatabaseUnavailableError(message) from error


async def check_database(engine: AsyncEngine) -> None:
    """Run a trivial query for the readiness probe, or raise `DatabaseUnavailableError`."""
    try:
        async with asyncio.timeout(_READINESS_TIMEOUT_SECONDS):
            await _ping(engine)
    except (SQLAlchemyError, OSError, TimeoutError) as error:
        message = "Database check failed"
        raise DatabaseUnavailableError(message) from error
