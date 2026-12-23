"""The FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from fastapi import FastAPI

from ingest_merge import __version__
from ingest_merge.api.health import router as health_router
from ingest_merge.infra.database import open_pool
from ingest_merge.infra.logging import configure_logging
from ingest_merge.settings import Settings, load_settings

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

__all__ = ["create_app"]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Settings are validated here, so a bad value stops the start-up."""
    resolved = settings or load_settings()
    logger = configure_logging(resolved.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        pool = await open_pool(resolved)
        app.state.pool = pool
        logger.info("database pool open")
        try:
            yield
        finally:
            await pool.close()
            logger.info("database pool closed")

    app = FastAPI(title="ingest-merge", version=__version__, lifespan=lifespan)
    app.include_router(health_router)
    return app
