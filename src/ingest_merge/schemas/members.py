"""The request and response models for lookup, search and worklists."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from ingest_merge.domain.models import GoldenView

__all__ = ["GoldenOut", "LookupRequest", "MemberPage", "WorklistEntry", "golden_out"]

_PHONE_DIGITS = 10


class LookupRequest(BaseModel):
    """The body of a member lookup. The key travels in the body, never in the URL."""

    member_key: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class GoldenOut(BaseModel):
    """A golden record as the API returns it."""

    golden_id: str
    member_keys: list[str]
    first_name: str
    last_name: str
    sex: str | None
    birth_year: int | None
    preferred_language: str | None
    phone: str | None
    care_manager: str | None
    risk_level: str | None
    open_gaps: list[str]
    last_contact_at: dt.datetime | None
    last_contact_outcome: str | None
    opt_out: str
    deceased_date: dt.date | None
    do_not_contact: bool
    consent_unknown: bool
    conflicts: list[str]


class WorklistEntry(GoldenOut):
    """A golden record with its position on a worklist."""

    rank: int
    score: float
    notes: list[str]


class MemberPage(BaseModel):
    """One page of golden records."""

    items: list[GoldenOut]
    limit: int
    offset: int


def _format_phone(digits: str | None) -> str | None:
    if digits is None or len(digits) != _PHONE_DIGITS:
        return digits
    return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"


def golden_out(view: GoldenView) -> GoldenOut:
    """Convert a stored golden record to its response model."""
    f = view.fields
    return GoldenOut(
        golden_id=f"G-{view.golden_id:08d}",
        member_keys=list(view.member_keys),
        first_name=f.first_name,
        last_name=f.last_name,
        sex=f.sex,
        birth_year=f.birth_year,
        preferred_language=f.preferred_language,
        phone=_format_phone(f.phone),
        care_manager=f.care_manager,
        risk_level=f.risk_level,
        open_gaps=list(f.open_gaps),
        last_contact_at=f.last_contact_at,
        last_contact_outcome=f.last_contact_outcome,
        opt_out=f.opt_out.value,
        deceased_date=f.deceased_date,
        do_not_contact=f.do_not_contact,
        consent_unknown=f.consent_unknown,
        conflicts=list(f.conflicts),
    )
