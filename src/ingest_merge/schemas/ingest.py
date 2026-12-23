"""The ingest response model."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from ingest_merge.domain.models import RunSummary

__all__ = ["RunOut", "run_out"]


class RunOut(BaseModel):
    """The counts of one ingest run."""

    run_id: int
    replay: bool
    received: int
    inserted: int
    updated: int
    unchanged: int
    flagged: int
    rejected: int


def run_out(summary: RunSummary) -> RunOut:
    """Convert an ingest summary to its response model."""
    return RunOut(
        run_id=summary.run_id,
        replay=summary.replay,
        received=summary.received,
        inserted=summary.inserted,
        updated=summary.updated,
        unchanged=summary.unchanged,
        flagged=summary.flagged,
        rejected=summary.rejected,
    )
