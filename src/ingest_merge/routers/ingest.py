"""The ingest endpoint."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Body, status

from ingest_merge.dependencies import IngestServiceDep
from ingest_merge.domain.page import parse_page
from ingest_merge.exception_handlers import error_responses
from ingest_merge.logging_config import LOGGER_NAME
from ingest_merge.schemas.examples import INGEST_PAGE_EXAMPLES
from ingest_merge.schemas.ingest import PageIn, RunOut, run_out
from ingest_merge.security import TenantDep

__all__ = ["router"]

router = APIRouter(prefix="/v1/ingest", tags=["ingest"])
_logger = logging.getLogger(LOGGER_NAME)


@router.post(
    "/pages",
    summary="Ingest one export page",
    operation_id="ingest_page",
    response_description="The counts of the run.",
    status_code=status.HTTP_200_OK,
    responses={**error_responses(401, 413, 422, 503, 500, challenge="Bearer")},
)
async def ingest_member_page(
    tenant: TenantDep,
    service: IngestServiceDep,
    page: Annotated[PageIn, Body(openapi_examples=INGEST_PAGE_EXAMPLES)],
) -> RunOut:
    """Store a page of the member export. Sending the same page again changes nothing.

    A row without a usable `member_key` is rejected and recorded. A row with a bad value is
    kept, the value is cleared and the row is flagged. The response counts each outcome.
    """
    summary = await service.ingest_page(tenant, parse_page(page.model_dump(mode="json")))
    _logger.info(
        "ingest run %s: received=%s inserted=%s updated=%s unchanged=%s flagged=%s rejected=%s",
        summary.run_id, summary.received, summary.inserted, summary.updated,
        summary.unchanged, summary.flagged, summary.rejected,
    )  # fmt: skip
    return run_out(summary)
