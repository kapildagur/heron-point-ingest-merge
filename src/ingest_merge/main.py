"""The FastAPI application factory."""

from __future__ import annotations

import asyncio
import re
import uuid
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from asgi_correlation_id import CorrelationIdMiddleware
from fastapi import FastAPI

from ingest_merge import __version__
from ingest_merge.config import Settings, load_settings
from ingest_merge.db.engine import create_database, verify_database
from ingest_merge.db.migrate import upgrade_to_head
from ingest_merge.exception_handlers import install_exception_handlers
from ingest_merge.logging_config import configure_logging
from ingest_merge.middleware import AccessLogMiddleware, BodySizeLimitMiddleware
from ingest_merge.reference_data import load_nicknames
from ingest_merge.routers import admin, health, ingest, members

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

__all__ = ["create_app"]

# An incoming id is untrusted input, so only a short, plain value is accepted.
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{8,64}")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Settings are validated here, so a bad value stops the start-up."""
    resolved = settings or load_settings()
    logger = configure_logging(resolved.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        engine, sessions = create_database(resolved)
        app.state.engine = engine
        app.state.sessions = sessions
        try:
            await verify_database(engine, resolved.db_connect_timeout_seconds)
            logger.info("database reachable")
            await asyncio.to_thread(upgrade_to_head, resolved.database_url.get_secret_value())
            logger.info("database schema is at the latest revision")
            yield
        finally:
            await engine.dispose()
            logger.info("database engine disposed")

    app = FastAPI(title="ingest-merge", version=__version__, lifespan=lifespan)
    app.state.settings = resolved
    # Reference data is read here, so a bad file stops the start and not a request.
    app.state.nicknames = load_nicknames(resolved.nickname_file)
    for router in (health.router, ingest.router, members.router, admin.router):
        app.include_router(router)
    install_exception_handlers(app)
    # The last middleware added is the outermost, so the id exists when the access log writes.
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=resolved.max_body_bytes)
    app.add_middleware(AccessLogMiddleware)
    app.add_middleware(
        CorrelationIdMiddleware,
        header_name="X-Request-ID",
        generator=lambda: uuid.uuid4().hex,
        validator=lambda value: bool(_SAFE_REQUEST_ID.fullmatch(value)),
    )
    return app
