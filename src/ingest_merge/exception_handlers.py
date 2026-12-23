"""Maps domain and framework errors to RFC 9457 problem documents, in one place."""

from __future__ import annotations

import http
import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from ingest_merge.domain.errors import (
    DatabaseUnavailableError,
    InvalidDeadlineFileError,
    InvalidPageError,
    MemberNotFoundError,
)
from ingest_merge.logging_config import LOGGER_NAME
from ingest_merge.responses import PROBLEM_MEDIA_TYPE, problem
from ingest_merge.schemas.examples import PROBLEM_EXAMPLES
from ingest_merge.schemas.problem import Problem

__all__ = ["error_responses", "install_exception_handlers"]

_logger = logging.getLogger(LOGGER_NAME)


def error_responses(
    *statuses: int, challenge: str | None = None
) -> dict[int | str, dict[str, Any]]:
    """Describe the problem responses of a route in the OpenAPI document, each with an example.

    `challenge` names the authentication scheme that a `401` answers with in `WWW-Authenticate`.
    """
    described: dict[int | str, dict[str, Any]] = {}
    for status in statuses:
        entry: dict[str, Any] = {
            "model": Problem,
            "description": http.HTTPStatus(status).phrase,
            "content": {PROBLEM_MEDIA_TYPE: {"example": PROBLEM_EXAMPLES[status]}},
        }
        if status == http.HTTPStatus.UNAUTHORIZED and challenge:
            entry["headers"] = {
                "WWW-Authenticate": {
                    "description": f"The scheme to authenticate with: `{challenge}`.",
                    "schema": {"type": "string", "examples": [challenge]},
                }
            }
        described[status] = entry
    return described


def install_exception_handlers(app: FastAPI) -> None:
    """Register the handlers that turn exceptions into problem documents."""

    @app.exception_handler(InvalidPageError)
    async def _invalid_page(_request: Request, error: InvalidPageError) -> JSONResponse:
        return problem(422, "Invalid page", str(error))

    @app.exception_handler(InvalidDeadlineFileError)
    async def _invalid_deadlines(
        _request: Request, error: InvalidDeadlineFileError
    ) -> JSONResponse:
        return problem(422, "Invalid deadlines file", str(error))

    @app.exception_handler(MemberNotFoundError)
    async def _not_found(_request: Request, error: MemberNotFoundError) -> JSONResponse:
        return problem(404, "Member not found", str(error))

    @app.exception_handler(DatabaseUnavailableError)
    async def _unavailable(_request: Request, error: DatabaseUnavailableError) -> JSONResponse:
        return problem(503, "Database unavailable", str(error))

    @app.exception_handler(RequestValidationError)
    async def _validation(_request: Request, error: RequestValidationError) -> JSONResponse:
        # The input is left out of the body: it may be a member identifier.
        errors = [
            {"loc": [str(part) for part in item["loc"]], "msg": item["msg"], "type": item["type"]}
            for item in error.errors()
        ]
        return problem(422, "Invalid request", "The request did not pass validation", errors=errors)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_request: Request, error: StarletteHTTPException) -> JSONResponse:
        title = http.HTTPStatus(error.status_code).phrase
        return problem(error.status_code, title, str(error.detail), headers=error.headers)

    @app.exception_handler(Exception)
    async def _unexpected(_request: Request, error: Exception) -> JSONResponse:
        _logger.error("unhandled %s", type(error).__name__, exc_info=error)
        return problem(500, "Internal error")
