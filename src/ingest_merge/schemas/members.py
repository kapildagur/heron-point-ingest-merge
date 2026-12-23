"""The request and response models for lookup, search and worklists."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

from ingest_merge.schemas.examples import GOLDEN_EXAMPLE, TODAYS_EXAMPLE, WORKLIST_EXAMPLE

if TYPE_CHECKING:
    from ingest_merge.domain.models import GoldenView, TodaysTwenty, UrgentGap

__all__ = [
    "GoldenOut",
    "LookupRequest",
    "MemberPage",
    "TodaysEntry",
    "TodaysTwentyOut",
    "UrgentGapOut",
    "WorklistEntry",
    "golden_out",
    "todays_out",
]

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


class UrgentGapOut(BaseModel):
    """An open gap whose deadline is close."""

    measure: str = Field(description="The quality measure code, such as COL-E.")
    close_by: dt.date = Field(description="The date by which the gap should be closed.")
    days_left: int = Field(description="Days from the as-of date to the deadline.")


class TodaysEntry(GoldenOut):
    """A golden record on today's 20."""

    rank: int = Field(description="Position on the list, from 1.")
    score: float = Field(
        description="The worklist score. It orders members inside their group. The deadline "
        "is not part of it."
    )
    bucket: Literal["closing_soon", "standard"] = Field(
        description="`closing_soon` for a member with an urgent gap. These come first."
    )
    urgent_gaps: list[UrgentGapOut] = Field(
        description="Open gaps whose deadline is 0 to 29 days after the as-of date."
    )
    notes: list[str] = Field(
        description="As on the worklist, plus `deadline_passed` when an open gap is overdue."
    )


class TodaysTwentyOut(BaseModel):
    """A care manager's list for one day."""

    model_config = ConfigDict(json_schema_extra={"examples": [TODAYS_EXAMPLE]})

    care_manager: str = Field(description="The care manager the list is for.")
    as_of: dt.date = Field(description="The day the deadlines were measured from.")
    ranking: str = Field(
        description="The version of the ranking rule. It changes when the rule changes."
    )
    limit: int = Field(description="The most entries the list holds.")
    items: list[TodaysEntry] = Field(description="The entries, highest score first.")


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


def _urgent_out(gaps: tuple[UrgentGap, ...]) -> list[UrgentGapOut]:
    return [
        UrgentGapOut(measure=g.measure, close_by=g.close_by, days_left=g.days_left) for g in gaps
    ]


def todays_out(result: TodaysTwenty, notes: dict[int, list[str]]) -> TodaysTwentyOut:
    """Convert today's 20 to its response model; `notes` holds the worklist notes by rank."""
    items = []
    for entry in result.items:
        base = golden_out(entry.view)
        extra = [*notes[entry.rank], *(["deadline_passed"] if entry.overdue_gaps else [])]
        items.append(
            TodaysEntry(
                **base.model_dump(),
                rank=entry.rank,
                score=entry.score,
                bucket="closing_soon" if entry.urgent_gaps else "standard",
                urgent_gaps=_urgent_out(entry.urgent_gaps),
                notes=extra,
            )
        )
    return TodaysTwentyOut(
        care_manager=result.care_manager,
        as_of=result.as_of,
        ranking=result.ranking,
        limit=result.limit,
        items=items,
    )
