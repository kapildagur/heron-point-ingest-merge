"""Value objects shared by the core: source members, golden fields and rejects."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    import datetime as dt

__all__ = [
    "GoldenFields",
    "GoldenView",
    "Neighbour",
    "OptOut",
    "RankedMember",
    "Reject",
    "RunRecord",
    "RunSummary",
    "SourceMember",
    "StatusReport",
    "UpsertOutcome",
]


class OptOut(StrEnum):
    """The consent state of a member after normalising the source coding."""

    YES = "yes"
    NO = "no"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class SourceMember:
    """One row of an export page after validation."""

    member_key: str
    first_name: str
    last_name: str
    sex: str | None
    birth_year: int | None
    preferred_language: str | None
    phone: str | None
    care_manager: str | None
    risk_level: str | None
    open_gaps: tuple[str, ...]
    last_contact_at: dt.datetime | None
    last_contact_outcome: str | None
    opt_out: OptOut
    deceased: bool
    deceased_date: dt.date | None
    snapshot_date: dt.date
    flags: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Reject:
    """A row that could not be kept, with the reason and no member data."""

    reason: str


@dataclass(frozen=True, slots=True)
class GoldenFields:
    """The merged state of every source member linked to one person."""

    first_name: str
    last_name: str
    sex: str | None
    birth_year: int | None
    preferred_language: str | None
    phone: str | None
    care_manager: str | None
    risk_level: str | None
    open_gaps: tuple[str, ...]
    last_contact_at: dt.datetime | None
    last_contact_outcome: str | None
    opt_out: OptOut
    deceased_date: dt.date | None
    do_not_contact: bool
    consent_unknown: bool
    conflicts: tuple[str, ...]
    member_count: int


UpsertOutcome = Literal["inserted", "updated", "unchanged"]


@dataclass(frozen=True, slots=True)
class GoldenView:
    """A stored golden record with its id and the source keys merged into it."""

    golden_id: int
    fields: GoldenFields
    member_keys: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Neighbour:
    """A stored source member that shares a last name and birth year with a new one."""

    member: SourceMember
    golden_id: int | None


@dataclass(frozen=True, slots=True)
class RankedMember:
    """A golden record with its place on a worklist."""

    view: GoldenView
    rank: int
    score: float


@dataclass(frozen=True, slots=True)
class RunRecord:
    """Everything the store keeps about one ingest run."""

    page: int | None
    snapshot_date: dt.date
    content_hash: str
    replay: bool
    received: int
    inserted: int
    updated: int
    unchanged: int
    flags: tuple[tuple[str, str], ...]
    rejects: tuple[tuple[int, str], ...]


@dataclass(frozen=True, slots=True)
class RunSummary:
    """The counts of one ingest run."""

    run_id: int
    replay: bool
    received: int
    inserted: int
    updated: int
    unchanged: int
    flagged: int
    rejected: int


@dataclass(frozen=True, slots=True)
class StatusReport:
    """What the admin view shows for one tenant."""

    counts: dict[str, int]
    runs: list[dict[str, Any]]
    flags: list[dict[str, Any]]
    rejects: list[dict[str, Any]]
    review_candidates: list[dict[str, Any]]
