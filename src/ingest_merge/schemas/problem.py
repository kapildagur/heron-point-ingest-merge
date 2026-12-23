"""The error response model."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

__all__ = ["Problem"]


class Problem(BaseModel):
    """An RFC 9457 problem document."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    errors: list[dict[str, Any]] | None = None
