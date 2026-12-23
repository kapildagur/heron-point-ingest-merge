"""Decides whether two source members are the same person."""

from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ingest_merge.domain.models import SourceMember
    from ingest_merge.domain.nicknames import NicknameDirectory

__all__ = ["MatchKind", "candidate_reason", "match_kind"]


class MatchKind(StrEnum):
    """How strongly two members match."""

    AUTO = "auto"
    CANDIDATE = "candidate"
    NONE = "none"


def match_kind(a: SourceMember, b: SourceMember, names: NicknameDirectory) -> MatchKind:
    """Return AUTO only when last name, birth year, phone and first name all agree."""
    same_last = bool(a.last_name) and a.last_name.casefold() == b.last_name.casefold()
    same_year = a.birth_year is not None and a.birth_year == b.birth_year
    if not (same_last and same_year):
        return MatchKind.NONE
    same_phone = a.phone is not None and a.phone == b.phone
    same_first = names.equivalent(a.first_name, b.first_name)
    if not (same_phone or same_first):
        return MatchKind.NONE
    if same_phone and same_first and not (a.deceased or b.deceased):
        return MatchKind.AUTO
    return MatchKind.CANDIDATE


def candidate_reason(a: SourceMember, b: SourceMember) -> str:
    """Say why two members that nearly match were not merged."""
    if a.deceased or b.deceased:
        return "deceased_member"
    if a.phone is not None and a.phone == b.phone:
        return "first_names_differ"
    return "phones_differ"
