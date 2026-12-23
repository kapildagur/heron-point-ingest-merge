"""Access logging: one line per request with the route template, never the path."""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

from starlette import status
from starlette.exceptions import HTTPException

from ingest_merge.logging_config import LOGGER_NAME
from ingest_merge.responses import problem

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Message, Receive, Scope, Send

__all__ = ["AccessLogMiddleware", "BodySizeLimitMiddleware"]

_logger = logging.getLogger(LOGGER_NAME)
_MS = 1000


class AccessLogMiddleware:
    """Logs method, route template, status and duration, but not the path, which can hold a name."""

    def __init__(self, app: ASGIApp) -> None:
        """Wrap `app`."""
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Handle one ASGI call; non-HTTP calls pass through."""
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        started = time.perf_counter()
        status_code = 500

        async def capture_status(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self._app(scope, receive, capture_status)
        finally:
            route = scope.get("route")
            _logger.info(
                "%s %s %s %.0fms",
                scope["method"],
                getattr(route, "path", "unmatched"),
                status_code,
                (time.perf_counter() - started) * _MS,
            )


class BodySizeLimitMiddleware:
    """Refuses a request body above the limit before the application reads it all.

    A declared `Content-Length` is checked first. A body without one is counted as it streams,
    and the 413 is raised as an `HTTPException`, which FastAPI passes on untouched.
    """

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        """Wrap `app` and refuse bodies larger than `max_bytes`."""
        self._app = app
        self._max_bytes = max_bytes

    def _detail(self) -> str:
        return f"Body is larger than {self._max_bytes} bytes"

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Handle one ASGI call; non-HTTP calls pass through."""
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        declared = dict(scope["headers"]).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > self._max_bytes:
            await problem(413, "Content Too Large", self._detail())(scope, receive, send)
            return
        received = 0

        async def counting_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self._max_bytes:
                    raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, self._detail())
            return message

        await self._app(scope, counting_receive, send)
