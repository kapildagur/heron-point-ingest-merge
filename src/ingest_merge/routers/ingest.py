"""The ingest endpoint."""

from __future__ import annotations

import logging
from typing import Annotated, Any

from fastapi import APIRouter, Body, status

from ingest_merge.dependencies import IngestServiceDep
from ingest_merge.domain.page import parse_page
from ingest_merge.exception_handlers import error_responses
from ingest_merge.logging_config import LOGGER_NAME
from ingest_merge.schemas.ingest import RunOut, run_out
from ingest_merge.security import TenantDep

__all__ = ["router"]

router = APIRouter(prefix="/v1/ingest", tags=["ingest"])
_logger = logging.getLogger(LOGGER_NAME)


@router.post(
    "/pages",
    summary="Ingest one export page",
    operation_id="ingest_page",
    status_code=status.HTTP_200_OK,
    responses=error_responses(401, 413, 422),
)
async def ingest_member_page(
    tenant: TenantDep, service: IngestServiceDep, document: Annotated[dict[str, Any], Body()]
) -> RunOut:
    """Store a page of the member export. Sending the same page again changes nothing."""
    summary = await service.ingest_page(tenant, parse_page(document))
    _logger.info(
        "ingest run %s: received=%s inserted=%s updated=%s unchanged=%s flagged=%s rejected=%s",
        summary.run_id, summary.received, summary.inserted, summary.updated,
        summary.unchanged, summary.flagged, summary.rejected,
    )  # fmt: skip
    return run_out(summary)
