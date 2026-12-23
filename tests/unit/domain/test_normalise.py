from __future__ import annotations

import datetime as dt
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ingest_merge.domain.models import OptOut, Reject, SourceMember
from ingest_merge.domain.normalise import normalise_opt_out, normalise_phone, parse_member
from tests.unit.domain.factories import SNAPSHOT, raw_row


def _member(**overrides: Any) -> SourceMember:
    result = parse_member(raw_row(**overrides), SNAPSHOT)
    assert isinstance(result, SourceMember)
    return result


@pytest.mark.parametrize("value", ["yes", "Y", "y", "TRUE", "true", "1", 1, True])
def test_opt_out_codings_that_mean_yes(value: object) -> None:
    assert normalise_opt_out(value) == (OptOut.YES, None)


@pytest.mark.parametrize("value", ["no", "N", "n", "FALSE", "0", 0, False])
def test_opt_out_codings_that_mean_no(value: object) -> None:
    assert normalise_opt_out(value) == (OptOut.NO, None)


@pytest.mark.parametrize("value", ["", "  ", None])
def test_blank_opt_out_is_unknown_without_a_flag(value: object) -> None:
    assert normalise_opt_out(value) == (OptOut.UNKNOWN, None)


def test_unrecognised_opt_out_is_unknown_and_flagged() -> None:
    assert normalise_opt_out("maybe") == (OptOut.UNKNOWN, "unrecognised_opt_out")


@pytest.mark.parametrize(
    ("raw", "digits", "flag"),
    [
        ("(414) 555-0178", "4145550178", None),
        ("414-555-0178", "4145550178", None),
        ("(414) 555-01", None, "invalid_phone"),
        ("000-000-0000", None, "invalid_phone"),
        ("5550100", None, "invalid_phone"),
        ("N/A", None, "invalid_phone"),
        ("", None, "missing_phone"),
        (None, None, "missing_phone"),
    ],
)
def test_phone_is_ten_digits_or_null_with_a_flag(
    raw: object, digits: str | None, flag: str | None
) -> None:
    assert normalise_phone(raw) == (digits, flag)


@given(st.text())
def test_phone_result_is_never_anything_but_ten_digits_or_none(raw: str) -> None:
    digits, _ = normalise_phone(raw)
    assert digits is None or (len(digits) == 10 and digits.isdigit())


@given(st.one_of(st.none(), st.text(), st.integers(), st.booleans()))
def test_opt_out_never_raises_and_always_returns_a_state(raw: object) -> None:
    state, _ = normalise_opt_out(raw)
    assert state in set(OptOut)


@pytest.mark.parametrize("key", [None, "", "  ", "has space", "x" * 65, "-leading", 7])
def test_a_bad_member_key_rejects_the_row(key: object) -> None:
    assert parse_member(raw_row(member_key=key), SNAPSHOT) == Reject("invalid_member_key")


def test_a_row_that_is_not_an_object_is_rejected() -> None:
    assert parse_member(["x"], SNAPSHOT) == Reject("row_is_not_an_object")


def test_a_clean_row_has_no_flags() -> None:
    row = _member()
    assert row.flags == ()
    assert row.phone == "4145550178"
    assert row.snapshot_date == SNAPSHOT


def test_a_bad_phone_keeps_the_member_and_flags_it() -> None:
    row = _member(phone="N/A")
    assert row.phone is None
    assert "invalid_phone" in row.flags


def test_a_deceased_date_marks_the_member_deceased() -> None:
    row = _member(deceased_date="2026-12-10")
    assert row.deceased
    assert row.deceased_date == dt.date(2026, 12, 10)


def test_an_unreadable_deceased_date_still_counts_as_deceased() -> None:
    row = _member(deceased_date="last spring")
    assert row.deceased
    assert row.deceased_date is None
    assert "invalid_deceased_date" in row.flags


def test_open_gaps_are_sorted_and_deduplicated() -> None:
    assert _member(open_gaps=["COL-E", "CBP", "CBP"]).open_gaps == ("CBP", "COL-E")


def test_open_gaps_that_are_not_a_list_are_dropped_and_flagged() -> None:
    row = _member(open_gaps="CBP")
    assert row.open_gaps == ()
    assert "invalid_open_gaps" in row.flags


@pytest.mark.parametrize(
    ("field", "value", "flag"),
    [
        ("birth_year", "1949", "invalid_birth_year"),
        ("birth_year", True, "invalid_birth_year"),
        ("birth_year", 1700, "invalid_birth_year"),
        ("risk_level", "Extreme", "invalid_risk_level"),
        ("last_contact_at", "yesterday", "invalid_last_contact_at"),
        ("first_name", "", "invalid_name"),
        ("last_name", "x" * 101, "invalid_name"),
    ],
)
def test_a_bad_field_is_flagged_and_the_row_is_kept(field: str, value: object, flag: str) -> None:
    assert flag in _member(**{field: value}).flags


def test_a_timestamp_without_a_zone_is_read_as_utc() -> None:
    row = _member(last_contact_at="2026-09-22T22:18:00")
    assert row.last_contact_at == dt.datetime(2026, 9, 22, 22, 18, tzinfo=dt.UTC)


def test_risk_level_is_matched_without_regard_to_case() -> None:
    assert _member(risk_level="very high").risk_level == "Very High"
