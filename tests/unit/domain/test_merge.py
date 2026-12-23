from __future__ import annotations

import datetime as dt

from ingest_merge.domain.merge import build_golden
from ingest_merge.domain.models import OptOut
from tests.unit.domain.factories import member

OLD = dt.date(2026, 11, 1)
NEW = dt.date(2026, 12, 15)


def test_open_gaps_are_the_union_of_every_member() -> None:
    golden = build_golden(
        [
            member(member_key="A", open_gaps=("CBP", "COL-E")),
            member(member_key="B", open_gaps=("BCS-E", "CBP", "COL-E")),
        ]
    )
    assert golden.open_gaps == ("BCS-E", "CBP", "COL-E")


def test_the_newer_snapshot_wins_a_conflicting_field_and_the_conflict_is_listed() -> None:
    golden = build_golden(
        [
            member(member_key="A", care_manager="Farouk S.", snapshot_date=OLD),
            member(member_key="B", care_manager="Engstrom K.", snapshot_date=NEW),
        ]
    )
    assert golden.care_manager == "Engstrom K."
    assert golden.conflicts == ("care_manager",)


def test_a_field_that_agrees_is_not_a_conflict() -> None:
    golden = build_golden([member(member_key="A"), member(member_key="B")])
    assert golden.conflicts == ()


def test_the_longer_first_name_is_kept() -> None:
    golden = build_golden(
        [member(member_key="A", first_name="Kate"), member(member_key="B", first_name="Katherine")]
    )
    assert golden.first_name == "Katherine"


def test_a_missing_value_is_filled_from_the_other_member() -> None:
    golden = build_golden(
        [
            member(member_key="A", phone=None, snapshot_date=NEW),
            member(member_key="B", phone="4145550178", snapshot_date=OLD),
        ]
    )
    assert golden.phone == "4145550178"


def test_any_opt_out_makes_the_record_do_not_contact_even_from_an_older_snapshot() -> None:
    golden = build_golden(
        [
            member(member_key="A", opt_out=OptOut.NO, snapshot_date=NEW),
            member(member_key="B", opt_out=OptOut.YES, snapshot_date=OLD),
        ]
    )
    assert golden.opt_out is OptOut.YES
    assert golden.do_not_contact


def test_a_deceased_member_is_do_not_contact_whatever_the_opt_out_says() -> None:
    golden = build_golden(
        [member(opt_out=OptOut.NO, deceased=True, deceased_date=dt.date(2026, 12, 5))]
    )
    assert golden.do_not_contact
    assert golden.deceased_date == dt.date(2026, 12, 5)


def test_a_blank_opt_out_is_contactable_and_marked_consent_unknown() -> None:
    golden = build_golden([member(opt_out=OptOut.UNKNOWN)])
    assert not golden.do_not_contact
    assert golden.consent_unknown


def test_a_recorded_no_beats_an_unknown() -> None:
    golden = build_golden(
        [member(member_key="A", opt_out=OptOut.UNKNOWN), member(member_key="B", opt_out=OptOut.NO)]
    )
    assert golden.opt_out is OptOut.NO
    assert not golden.consent_unknown


def test_the_most_recent_contact_and_its_outcome_are_kept() -> None:
    early = dt.datetime(2026, 8, 1, tzinfo=dt.UTC)
    late = dt.datetime(2026, 9, 8, tzinfo=dt.UTC)
    golden = build_golden(
        [
            member(member_key="A", last_contact_at=early, last_contact_outcome="voicemail"),
            member(member_key="B", last_contact_at=late, last_contact_outcome="reached"),
        ]
    )
    assert golden.last_contact_at == late
    assert golden.last_contact_outcome == "reached"


def test_a_single_member_with_no_contact_has_none() -> None:
    golden = build_golden([member()])
    assert golden.last_contact_at is None
    assert golden.member_count == 1
