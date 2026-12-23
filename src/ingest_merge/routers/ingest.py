"""The ingest endpoint."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Body, Request, status

from ingest_merge.dependencies import DeadlineServiceDep, IngestServiceDep
from ingest_merge.domain.errors import InvalidDeadlineFileError
from ingest_merge.domain.page import parse_page
from ingest_merge.exception_handlers import error_responses
from ingest_merge.logging_config import LOGGER_NAME
from ingest_merge.schemas.deadlines import DeadlineLoadOut, deadline_load_out
from ingest_merge.schemas.examples import DEADLINE_CSV_EXAMPLES, INGEST_PAGE_EXAMPLES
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


@router.post(
    "/gap-deadlines",
    summary="Load gap deadlines from a CSV file",
    operation_id="load_gap_deadlines",
    response_description="What the load stored, left unchanged and refused.",
    responses=error_responses(401, 413, 422, 503, 500, challenge="Bearer"),
    openapi_extra={
        "requestBody": {
            "required": True,
            "description": "A CSV file with the columns `member_key`, `measure` and `close_by`.",
            "content": {
                "text/csv": {"schema": {"type": "string"}, "examples": DEADLINE_CSV_EXAMPLES}
            },
        }
    },
)
async def load_gap_deadlines(
    request: Request, tenant: TenantDep, service: DeadlineServiceDep
) -> DeadlineLoadOut:
    """Store the close-by date of each member's gap per measure.

    Sending the same file again changes nothing, and a changed date replaces the old one. A row
    that cannot be read is refused with its reason and the others are kept. A deadline for a
    member that is not stored yet is kept and counted in `unknown_members`.
    """
    try:
        text = (await request.body()).decode("utf-8-sig")
    except UnicodeDecodeError as error:
        message = "The file is not UTF-8 text"
        raise InvalidDeadlineFileError(message) from error
    return deadline_load_out(await service.load(tenant, text))
