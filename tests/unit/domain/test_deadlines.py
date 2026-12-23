from __future__ import annotations

import datetime as dt

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ingest_merge.domain.deadlines import parse_gap_deadlines, split_gaps
from ingest_merge.domain.errors import InvalidDeadlineFileError
from ingest_merge.domain.merge import build_golden
from ingest_merge.domain.ranking import RankingWeights, score
from tests.unit.domain.factories import member

HEADER = "member_key,measure,close_by\n"
TODAY = dt.date(2026, 12, 23)


def test_a_file_is_read_row_by_row() -> None:
    parsed = parse_gap_deadlines(HEADER + "A-1,CBP,2027-01-14\nB-2,COL-E,2027-02-01\n")
    assert parsed.received == 2
    assert [(d.member_key, d.measure, d.close_by) for d in parsed.rows] == [
        ("A-1", "CBP", dt.date(2027, 1, 14)),
        ("B-2", "COL-E", dt.date(2027, 2, 1)),
    ]


def test_a_year_first_date_with_slashes_is_read() -> None:
    assert parse_gap_deadlines(HEADER + "A-1,CBP,2027/01/12\n").rows[0].close_by == dt.date(
        2027, 1, 12
    )


@pytest.mark.parametrize("value", ["01/19/2027", "19-01-2027", "soon", "", "2027-13-40"])
def test_a_date_that_cannot_be_read_unambiguously_is_rejected(value: str) -> None:
    parsed = parse_gap_deadlines(HEADER + f"A-1,CBP,{value}\nB-2,CBP,2027-01-14\n")
    assert parsed.rejects == ((1, "invalid_close_by"),)
    assert [d.member_key for d in parsed.rows] == ["B-2"]


@pytest.mark.parametrize(
    ("row", "reason"),
    [("bad key,CBP,2027-01-14", "invalid_member_key"), ("A-1,cbp,2027-01-14", "invalid_measure")],
)
def test_a_bad_key_or_measure_is_rejected_with_its_reason(row: str, reason: str) -> None:
    assert parse_gap_deadlines(HEADER + row + "\n").rejects == ((1, reason),)


def test_a_repeated_row_is_kept_once_and_a_later_date_wins() -> None:
    parsed = parse_gap_deadlines(
        HEADER + "A-1,CBP,2027-01-14\nA-1,CBP,2027-01-14\nA-1,CBP,2027-02-01\n"
    )
    assert parsed.received == 3
    assert [d.close_by for d in parsed.rows] == [dt.date(2027, 2, 1)]


@pytest.mark.parametrize(
    "text", ["", "member,measure,date\nA-1,CBP,2027-01-14\n", "member_key,measure\nA-1,CBP\n"]
)
def test_a_file_without_the_required_columns_is_refused(text: str) -> None:
    with pytest.raises(InvalidDeadlineFileError, match="member_key, measure, close_by"):
        parse_gap_deadlines(text)


@pytest.mark.parametrize(
    ("days", "bucket"),
    [(-1, "overdue"), (0, "urgent"), (1, "urgent"), (29, "urgent"), (30, "none"), (65, "none")],
)
def test_the_thirty_day_line_falls_between_29_and_30_days(days: int, bucket: str) -> None:
    urgent, overdue = split_gaps(["CBP"], {"CBP": TODAY + dt.timedelta(days=days)}, TODAY, 30)
    assert {"urgent": bool(urgent), "overdue": bool(overdue)} == {
        "urgent": bucket == "urgent",
        "overdue": bucket == "overdue",
    }


def test_a_deadline_for_a_gap_that_is_not_open_counts_for_nothing() -> None:
    assert split_gaps(["CBP"], {"COL-E": TODAY}, TODAY, 30) == ((), ())


def test_the_window_comes_from_the_caller() -> None:
    deadline = {"CBP": TODAY + dt.timedelta(days=40)}
    assert split_gaps(["CBP"], deadline, TODAY, 30)[0] == ()
    assert len(split_gaps(["CBP"], deadline, TODAY, 45)[0]) == 1


def test_urgent_gaps_are_listed_nearest_first() -> None:
    deadlines = {"CBP": TODAY + dt.timedelta(days=20), "COL-E": TODAY + dt.timedelta(days=5)}
    urgent, _ = split_gaps(["CBP", "COL-E"], deadlines, TODAY, 30)
    assert [g.measure for g in urgent] == ["COL-E", "CBP"]


def test_each_urgent_gap_adds_the_deadline_weight_to_the_score() -> None:
    golden = build_golden([member()])
    now = dt.datetime(2026, 12, 23, tzinfo=dt.UTC)
    weights = RankingWeights()
    assert score(golden, now, weights, urgent_gaps=2) - score(golden, now, weights) == 40.0


def test_a_zero_weight_leaves_the_score_unchanged() -> None:
    golden = build_golden([member()])
    now = dt.datetime(2026, 12, 23, tzinfo=dt.UTC)
    weights = RankingWeights(deadline=0.0)
    assert score(golden, now, weights, urgent_gaps=3) == score(golden, now, weights)


@given(st.integers(min_value=0, max_value=5))
def test_more_urgent_gaps_never_lower_the_score(urgent: int) -> None:
    golden = build_golden([member()])
    now = dt.datetime(2026, 12, 23, tzinfo=dt.UTC)
    weights = RankingWeights()
    assert score(golden, now, weights, urgent_gaps=urgent + 1) >= score(
        golden, now, weights, urgent_gaps=urgent
    )
