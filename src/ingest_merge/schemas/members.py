"""The request and response models for lookup, search and worklists."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from ingest_merge.schemas.examples import GOLDEN_EXAMPLE, WORKLIST_EXAMPLE

if TYPE_CHECKING:
    from ingest_merge.domain.models import GoldenView

__all__ = ["GoldenOut", "LookupRequest", "MemberPage", "WorklistEntry", "golden_out"]

_PHONE_DIGITS = 10


class LookupRequest(BaseModel):
    """The body of a member lookup. The key travels in the body, never in the URL."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"member_key": "SYN-M-812682"}]})

    member_key: str = Field(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
        description="A source member key: 1 to 64 letters, digits, dots, underscores or hyphens.",
    )


class GoldenOut(BaseModel):
    """A golden record: the merged, trusted record of one person."""

    model_config = ConfigDict(json_schema_extra={"examples": [GOLDEN_EXAMPLE]})

    golden_id: str = Field(description="Opaque id of the merged record.")
    member_keys: list[str] = Field(description="Every source key merged into this record.")
    first_name: str = Field(description="The fuller first name of the merged members.")
    last_name: str = Field(description="Last name.")
    sex: str | None = Field(description="Sex as recorded.")
    birth_year: int | None = Field(description="Year of birth.")
    preferred_language: str | None = Field(description="Preferred language code.")
    phone: str | None = Field(description="Phone as `(NNN) NNN-NNNN`, or null when unusable.")
    care_manager: str | None = Field(description="The care manager who owns the member.")
    risk_level: str | None = Field(description="Low, Moderate, High or Very High.")
    open_gaps: list[str] = Field(description="The union of the open care gaps of all members.")
    last_contact_at: dt.datetime | None = Field(description="Most recent outreach.")
    last_contact_outcome: str | None = Field(description="Outcome of that outreach.")
    opt_out: str = Field(description="`yes`, `no` or `unknown`, from every source combined.")
    deceased_date: dt.date | None = Field(description="Date of death, if any source reports it.")
    do_not_contact: bool = Field(description="True when any source opted out or reports a death.")
    consent_unknown: bool = Field(description="True when no source records a choice.")
    conflicts: list[str] = Field(description="Fields on which merged members disagree.")


class WorklistEntry(GoldenOut):
    """A golden record with its position on a worklist."""

    model_config = ConfigDict(json_schema_extra={"examples": [WORKLIST_EXAMPLE]})

    rank: int = Field(description="Position on the worklist, from 1.")
    score: float = Field(description="The ranking score; a higher score comes first.")
    notes: list[str] = Field(
        description="`consent_unknown`, `phone_missing`, `wrong_number` or `field_conflicts`."
    )


class MemberPage(BaseModel):
    """One page of golden records."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"items": [GOLDEN_EXAMPLE], "limit": 25, "offset": 0}]}
    )

    items: list[GoldenOut] = Field(description="The records on this page.")
    limit: int = Field(description="The page size asked for.")
    offset: int = Field(description="The number of records skipped.")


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
