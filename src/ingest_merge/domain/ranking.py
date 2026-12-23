"""Scores a golden record for a care manager's worklist."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ingest_merge.domain.models import GoldenFields

__all__ = ["RankingWeights", "score"]

_RISK_POINTS = {"Low": 1, "Moderate": 2, "High": 3, "Very High": 4}


@dataclass(frozen=True, slots=True)
class RankingWeights:
    """Weights of the worklist score; every field is set from configuration."""

    risk: float = 10.0
    gap: float = 5.0
    never_contacted_bonus: float = 3.0
    recent_contact_days: int = 7
    recent_contact_penalty: float = 8.0
    consent_unknown_penalty: float = 6.0
    unusable_phone_penalty: float = 15.0
    deadline: float = 20.0
    deadline_window_days: int = 30


def score(
    golden: GoldenFields, now: dt.datetime, weights: RankingWeights, urgent_gaps: int = 0
) -> float:
    """Return the score; a higher value comes first. Callers exclude do-not-contact records.

    Each urgent gap adds the deadline weight. With no urgent gaps, or a weight of 0, the score is
    the one the worklist uses.
    """
    total = weights.risk * _RISK_POINTS.get(golden.risk_level or "", 0)
    total += weights.gap * len(golden.open_gaps)
    if golden.last_contact_at is None:
        total += weights.never_contacted_bonus
    elif now - golden.last_contact_at < dt.timedelta(days=weights.recent_contact_days):
        total -= weights.recent_contact_penalty
    if golden.consent_unknown:
        total -= weights.consent_unknown_penalty
    if golden.phone is None or golden.last_contact_outcome == "wrong_number":
        total -= weights.unusable_phone_penalty
    return total + weights.deadline * urgent_gaps
