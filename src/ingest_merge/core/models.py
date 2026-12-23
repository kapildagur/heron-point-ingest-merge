"""Value objects shared by the core: source members, golden fields and rejects."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import datetime as dt

__all__ = ["GoldenFields", "OptOut", "Reject", "SourceMember"]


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
