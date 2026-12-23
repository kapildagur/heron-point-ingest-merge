"""The health response model."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ingest_merge.schemas.examples import HEALTH_EXAMPLES

__all__ = ["HealthStatus"]


class HealthStatus(BaseModel):
    """The body of a health response."""

    model_config = ConfigDict(json_schema_extra={"examples": [HEALTH_EXAMPLES["ok"]]})

    status: Literal["ok", "unavailable"] = Field(
        description="`ok`, or `unavailable` when the database does not answer."
    )
