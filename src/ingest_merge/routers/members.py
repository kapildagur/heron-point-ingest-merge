"""Lookup, search and worklist endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Query

from ingest_merge.dependencies import MemberServiceDep
from ingest_merge.exception_handlers import error_responses
from ingest_merge.schemas.members import (
    GoldenOut,
    LookupRequest,
    MemberPage,
    WorklistEntry,
    golden_out,
)
from ingest_merge.security import TenantDep

__all__ = ["router"]

router = APIRouter(prefix="/v1", tags=["members"])
CareManager = Annotated[str, Query(min_length=1, max_length=100)]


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
    responses=error_responses(401, 404, 422),
)
async def lookup_member(
    tenant: TenantDep, service: MemberServiceDep, body: LookupRequest
) -> GoldenOut:
    """Return the golden record that contains the source `member_key`, given in the body."""
    return golden_out(await service.lookup(tenant, body.member_key))


@router.get(
    "/members",
    summary="List a care manager's members",
    operation_id="search_members",
    responses=error_responses(401, 422),
)
async def search_members(
    tenant: TenantDep,
    service: MemberServiceDep,
    care_manager: CareManager,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MemberPage:
    """List golden records, including do-not-contact ones with their flag."""
    views = await service.search(tenant, care_manager, limit, offset)
    return MemberPage(items=[golden_out(v) for v in views], limit=limit, offset=offset)


@router.get(
    "/care-managers/{care_manager}/worklist",
    summary="Get a care manager's ranked worklist",
    operation_id="get_worklist",
    responses=error_responses(401, 422),
)
async def worklist(
    tenant: TenantDep,
    service: MemberServiceDep,
    care_manager: Annotated[str, Path(min_length=1, max_length=100)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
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
