"""Liveness and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Response, status

from ingest_merge.db.engine import check_database
from ingest_merge.dependencies import EngineDep
from ingest_merge.domain.errors import DatabaseUnavailableError
from ingest_merge.schemas.health import HealthStatus

__all__ = ["router"]

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def live() -> HealthStatus:
    """Report that the process is running."""
    return HealthStatus(status="ok")


@router.get("/ready", responses={503: {"model": HealthStatus}})
async def ready(engine: EngineDep, response: Response) -> HealthStatus:
    """Report that the database answers; returns 503 when it does not."""
    try:
        await check_database(engine)
    except DatabaseUnavailableError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthStatus(status="unavailable")
    return HealthStatus(status="ok")
