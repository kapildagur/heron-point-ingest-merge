"""Tidies the generated OpenAPI document."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ingest_merge.responses import PROBLEM_MEDIA_TYPE

if TYPE_CHECKING:
    from fastapi import FastAPI

__all__ = ["install_openapi_tidy"]


def _tidy(schema: dict[str, Any]) -> None:
    """Keep only `application/problem+json` on error responses that declare it.

    FastAPI adds the route's default media type, `application/json` or `text/html`, next to a
    declared model. That would tell a reader that errors come back in that format.
    """
    for operations in schema["paths"].values():
        for operation in operations.values():
            for code, response in operation["responses"].items():
                content = response.get("content", {})
                if int(code) >= 400 and PROBLEM_MEDIA_TYPE in content:  # noqa: PLR2004
                    for media_type in set(content) - {PROBLEM_MEDIA_TYPE}:
                        del content[media_type]


def install_openapi_tidy(app: FastAPI) -> None:
    """Replace `app.openapi` with a version that tidies the document once and caches it."""
    build = app.openapi

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            _tidy(build())
        return app.openapi_schema or {}

    app.openapi = openapi  # type: ignore[method-assign]  # FastAPI documents replacing it
