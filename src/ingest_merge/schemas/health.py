"""The health response model."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

__all__ = ["HealthStatus"]


class HealthStatus(BaseModel):
    """The body of a health response."""

    status: Literal["ok", "unavailable"]
