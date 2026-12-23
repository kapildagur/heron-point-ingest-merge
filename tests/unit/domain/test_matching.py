from __future__ import annotations

from ingest_merge.domain.matching import (
    MatchKind,
    candidate_reason,
    match_kind,
)
from tests.unit.domain.factories import NAMES, member


def test_nickname_variants_with_the_same_last_name_year_and_phone_merge() -> None:
    a = member(member_key="A", first_name="Michael")
    b = member(member_key="B", first_name="Mike")
    assert match_kind(a, b, NAMES) is MatchKind.AUTO


def test_a_shared_phone_alone_never_merges() -> None:
    a = member(member_key="A", first_name="Curtis", last_name="Cordova", birth_year=1950)
    b = member(member_key="B", first_name="Michael", last_name="Prewitt", birth_year=1949)
    assert match_kind(a, b, NAMES) is MatchKind.NONE


def test_same_last_name_year_and_phone_with_unrelated_first_names_is_a_candidate_only() -> None:
    a = member(member_key="A", first_name="Michael")
    b = member(member_key="B", first_name="Stanley")
    assert match_kind(a, b, NAMES) is MatchKind.CANDIDATE


def test_nickname_and_year_with_a_different_phone_is_a_candidate_only() -> None:
    a = member(member_key="A", first_name="Michael", phone="4145550178")
    b = member(member_key="B", first_name="Mike", phone="4145550999")
    assert match_kind(a, b, NAMES) is MatchKind.CANDIDATE


def test_a_deceased_member_is_never_merged_automatically() -> None:
    a = member(member_key="A", first_name="Michael", deceased=True)
    b = member(member_key="B", first_name="Mike")
    assert match_kind(a, b, NAMES) is MatchKind.CANDIDATE


def test_a_missing_phone_does_not_count_as_equal() -> None:
    a = member(member_key="A", first_name="Michael", phone=None)
    b = member(member_key="B", first_name="Mike", phone=None)
    assert match_kind(a, b, NAMES) is MatchKind.CANDIDATE


def test_a_missing_birth_year_never_matches() -> None:
    a = member(member_key="A", birth_year=None)
    b = member(member_key="B", birth_year=None)
    assert match_kind(a, b, NAMES) is MatchKind.NONE


def test_a_member_without_a_last_name_never_matches() -> None:
    a = member(member_key="A", last_name="")
    b = member(member_key="B", last_name="")
    assert match_kind(a, b, NAMES) is MatchKind.NONE


def test_the_reason_a_pair_was_not_merged_is_named() -> None:
    same_phone = (
        member(member_key="A", first_name="Michael"),
        member(member_key="B", first_name="Stanley"),
    )
    other_phone = (
        member(member_key="A", first_name="Michael"),
        member(member_key="B", first_name="Mike", phone="4145550999"),
    )
    deceased = (member(member_key="A", deceased=True), member(member_key="B"))
    assert candidate_reason(*same_phone) == "first_names_differ"
    assert candidate_reason(*other_phone) == "phones_differ"
    assert candidate_reason(*deceased) == "deceased_member"
