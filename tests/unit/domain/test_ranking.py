from __future__ import annotations

import datetime as dt

from ingest_merge.domain.merge import build_golden
from ingest_merge.domain.models import OptOut
from ingest_merge.domain.ranking import RankingWeights, score
from tests.unit.domain.factories import member

NOW = dt.datetime(2026, 12, 15, tzinfo=dt.UTC)
WEIGHTS = RankingWeights()


def _score(**overrides: object) -> float:
    return score(build_golden([member(**overrides)]), NOW, WEIGHTS)


def test_higher_risk_ranks_above_lower_risk() -> None:
    assert _score(risk_level="Very High") > _score(risk_level="Low")


def test_more_open_gaps_rank_higher() -> None:
    assert _score(open_gaps=("CBP", "COL-E", "BCS-E")) > _score(open_gaps=("CBP",))


def test_a_member_never_contacted_ranks_above_one_contacted_yesterday() -> None:
    yesterday = NOW - dt.timedelta(days=1)
    assert _score(last_contact_at=None) > _score(last_contact_at=yesterday)


def test_a_contact_older_than_the_cooldown_has_no_penalty() -> None:
    old = NOW - dt.timedelta(days=30)
    assert _score(last_contact_at=old) == _score(
        last_contact_at=old, last_contact_outcome="reached"
    )


def test_a_wrong_number_ranks_below_a_working_phone() -> None:
    old = NOW - dt.timedelta(days=30)
    wrong = _score(last_contact_at=old, last_contact_outcome="wrong_number")
    assert wrong < _score(last_contact_at=old, last_contact_outcome="voicemail")


def test_a_missing_phone_ranks_below_a_phone() -> None:
    assert _score(phone=None) < _score()


def test_consent_unknown_ranks_below_a_recorded_no() -> None:
    assert _score(opt_out=OptOut.UNKNOWN) < _score(opt_out=OptOut.NO)


def test_weights_come_from_the_caller() -> None:
    heavy = RankingWeights(risk=100.0)
    golden = build_golden([member(risk_level="High")])
    assert score(golden, NOW, heavy) > score(golden, NOW, WEIGHTS)


def test_an_unknown_risk_level_scores_no_risk_points() -> None:
    assert _score(risk_level=None) < _score(risk_level="Low")
