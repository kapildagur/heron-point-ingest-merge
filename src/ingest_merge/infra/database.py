"""The PostgreSQL connection pool."""

from __future__ import annotations

from typing import TYPE_CHECKING

from psycopg import Error as PsycopgError
from psycopg_pool import AsyncConnectionPool, PoolTimeout

from ingest_merge.core.errors import DatabaseUnavailableError

if TYPE_CHECKING:
    from ingest_merge.settings import Settings

__all__ = ["check_database", "open_pool"]


async def open_pool(settings: Settings) -> AsyncConnectionPool:
    """Open the pool and wait for a first connection, or raise `DatabaseUnavailableError`."""
    pool = AsyncConnectionPool(
        settings.database_url.get_secret_value(),
        min_size=settings.db_pool_min_size,
        max_size=settings.db_pool_max_size,
        open=False,
    )
    try:
        await pool.open(wait=True, timeout=settings.db_connect_timeout_seconds)
    except PoolTimeout as error:
        await pool.close()
        message = (
            f"Database did not accept a connection within {settings.db_connect_timeout_seconds}s"
        )
        raise DatabaseUnavailableError(message) from error
    return pool


async def check_database(pool: AsyncConnectionPool) -> None:
    """Run a trivial query, or raise `DatabaseUnavailableError`."""
    try:
        async with pool.connection(timeout=2.0) as connection:
            await connection.execute("SELECT 1")
    except (PsycopgError, PoolTimeout) as error:
        message = "Database check failed"
        raise DatabaseUnavailableError(message) from error
