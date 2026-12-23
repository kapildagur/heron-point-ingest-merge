"""Lookup, search and worklist endpoints."""

from __future__ import annotations

import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Body, Path, Query

from ingest_merge.dependencies import MemberServiceDep
from ingest_merge.domain.member_service import TODAYS_LIMIT
from ingest_merge.exception_handlers import error_responses
from ingest_merge.schemas.examples import LOOKUP_EXAMPLES
from ingest_merge.schemas.members import (
    GoldenOut,
    LookupRequest,
    MemberPage,
    TodaysTwentyOut,
    WorklistEntry,
    golden_out,
    todays_out,
)
from ingest_merge.security import TenantDep

__all__ = ["router"]

router = APIRouter(prefix="/v1", tags=["members"])
CareManager = Annotated[
    str,
    Query(
        min_length=1,
        max_length=100,
        description="The care manager's name as it appears on the records.",
        examples=["Huang J."],
    ),
]
Limit = Annotated[int, Query(ge=1, le=100, description="Page size.", examples=[25])]


def _notes(entry: GoldenOut) -> list[str]:
    notes = []
    if entry.consent_unknown:
        notes.append("consent_unknown")
    if entry.phone is None:
        notes.append("phone_missing")
    if entry.last_contact_outcome == "wrong_number":
        notes.append("wrong_number")
    if entry.conflicts:
        notes.append("field_conflicts")
    return notes


@router.post(
    "/members/lookup",
    summary="Look up a member by source key",
    operation_id="lookup_member",
    response_description="The merged record that contains the key.",
    responses=error_responses(401, 404, 422, 503, 500, challenge="Bearer"),
)
async def lookup_member(
    tenant: TenantDep,
    service: MemberServiceDep,
    body: Annotated[LookupRequest, Body(openapi_examples=LOOKUP_EXAMPLES)],
) -> GoldenOut:
    """Return the golden record that contains the source `member_key`, given in the body."""
    return golden_out(await service.lookup(tenant, body.member_key))


@router.get(
    "/members",
    summary="List a care manager's members",
    operation_id="search_members",
    response_description="One page of the care manager's records.",
    responses=error_responses(401, 422, 503, 500, challenge="Bearer"),
)
async def search_members(
    tenant: TenantDep,
    service: MemberServiceDep,
    care_manager: CareManager,
    limit: Limit = 25,
    offset: Annotated[int, Query(ge=0, description="Records to skip.", examples=[0])] = 0,
) -> MemberPage:
    """List golden records, including do-not-contact ones with their flag."""
    views = await service.search(tenant, care_manager, limit, offset)
    return MemberPage(items=[golden_out(v) for v in views], limit=limit, offset=offset)


@router.get(
    "/care-managers/{care_manager}/worklist",
    summary="Get a care manager's ranked worklist",
    operation_id="get_worklist",
    response_description="The ranked entries, highest score first.",
    responses=error_responses(401, 422, 503, 500, challenge="Bearer"),
)
async def worklist(
    tenant: TenantDep,
    service: MemberServiceDep,
    care_manager: Annotated[
        str,
        Path(
            min_length=1,
            max_length=100,
            description="The care manager's name as it appears on the records.",
            examples=["Huang J."],
        ),
    ],
    limit: Annotated[
        int, Query(ge=1, le=100, description="Entries to return.", examples=[20])
    ] = 20,
) -> list[WorklistEntry]:
    """Return the members who may be contacted, highest score first."""
    entries = []
    for ranked in await service.worklist(tenant, care_manager, limit):
        base = golden_out(ranked.view)
        entries.append(
            WorklistEntry(
                **base.model_dump(), rank=ranked.rank, score=ranked.score, notes=_notes(base)
            )
        )
    return entries


@router.get(
    "/care-managers/{care_manager}/todays-20",
    summary="Get a care manager's today's 20",
    operation_id="get_todays_20",
    response_description="At most 20 entries, with the as-of date and the ranking version.",
    responses=error_responses(401, 422, 503, 500, challenge="Bearer"),
)
async def todays_20(
    tenant: TenantDep,
    service: MemberServiceDep,
    care_manager: Annotated[
        str,
        Path(
            min_length=1,
            max_length=100,
            description="The care manager's name as it appears on the records.",
            examples=["Huang J."],
        ),
    ],
    as_of: Annotated[
        dt.date | None,
        Query(
            description="The day to measure deadlines from. Today, in UTC, when omitted.",
            examples=["2026-12-23"],
        ),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=TODAYS_LIMIT, description="Entries to return, at most 20.", examples=[20]),
    ] = TODAYS_LIMIT,
) -> TodaysTwentyOut:
    """Rank the care manager's contactable members for the day.

    Members with an open gap whose deadline is 0 to 29 days after the as-of date come first. Inside
    each group the order is the worklist order. Members who may not be contacted are never
    listed, and `GET .../worklist` keeps its own order.
    """
    result = await service.todays_20(tenant, care_manager, as_of=as_of, limit=limit)
    notes = {entry.rank: _notes(golden_out(entry.view)) for entry in result.items}
    return todays_out(result, notes)
