"""Liveness and readiness endpoints."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

from ingest_merge.core.errors import DatabaseUnavailableError
from ingest_merge.infra.database import check_database

__all__ = ["HealthStatus", "router"]

router = APIRouter(prefix="/health", tags=["health"])


class HealthStatus(BaseModel):
    """The body of a health response."""

    status: Literal["ok", "unavailable"]


@router.get("/live")
async def live() -> HealthStatus:
    """Report that the process is running."""
    return HealthStatus(status="ok")


@router.get("/ready", responses={503: {"model": HealthStatus}})
async def ready(request: Request, response: Response) -> HealthStatus:
    """Report that the database answers; returns 503 when it does not."""
    try:
        await check_database(request.app.state.pool)
    except DatabaseUnavailableError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthStatus(status="unavailable")
    return HealthStatus(status="ok")
