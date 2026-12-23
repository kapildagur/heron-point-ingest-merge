"""Decides whether two source members are the same person."""

from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ingest_merge.core.models import SourceMember

__all__ = ["MatchKind", "match_kind", "nickname_equivalent"]

_NICKNAME_GROUPS = (
    {"michael", "mike", "mikey", "mick"},
    {"katherine", "catherine", "kathryn", "kate", "katie", "kathy"},
    {"guadalupe", "lupe"},
    {"elizabeth", "liz", "beth", "eliza", "betty"},
    {"william", "bill", "billy", "will"},
    {"margaret", "maggie", "peggy", "peg"},
    {"alejandro", "alex"},
    {"francisco", "paco", "pancho", "frank"},
    {"patricia", "pat", "patty", "trish"},
    {"dolores", "lola", "dee"},
    {"jonathan", "jon", "jonny"},
    {"raymond", "ray"},
    {"desmond", "des"},
    {"stanley", "stan"},
    {"harold", "harry", "hal"},
    {"walter", "walt", "wally"},
    {"curtis", "curt"},
    {"vernon", "vern"},
    {"lucia", "lucy"},
)
_GROUP_OF = {name: index for index, group in enumerate(_NICKNAME_GROUPS) for name in group}


class MatchKind(StrEnum):
    """How strongly two members match."""

    AUTO = "auto"
    CANDIDATE = "candidate"
    NONE = "none"


def nickname_equivalent(first: str, second: str) -> bool:
    """Return True when the names are equal or belong to the same nickname group."""
    a, b = first.casefold().strip(), second.casefold().strip()
    if not a or not b:
        return False
    if a == b:
        return True
    return a in _GROUP_OF and _GROUP_OF.get(a) == _GROUP_OF.get(b)


def match_kind(a: SourceMember, b: SourceMember) -> MatchKind:
    """Return AUTO only when last name, birth year, phone and first name all agree."""
    same_last = bool(a.last_name) and a.last_name.casefold() == b.last_name.casefold()
    same_year = a.birth_year is not None and a.birth_year == b.birth_year
    if not (same_last and same_year):
        return MatchKind.NONE
    same_phone = a.phone is not None and a.phone == b.phone
    same_first = nickname_equivalent(a.first_name, b.first_name)
    if not (same_phone or same_first):
        return MatchKind.NONE
    if same_phone and same_first and not (a.deceased or b.deceased):
        return MatchKind.AUTO
    return MatchKind.CANDIDATE
