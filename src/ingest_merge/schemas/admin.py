"""The status response model."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

if TYPE_CHECKING:
    from ingest_merge.domain.models import StatusReport

__all__ = ["StatusOut", "status_out"]


class StatusOut(BaseModel):
    """What the status view shows for one tenant."""

    counts: dict[str, int]
    runs: list[dict[str, Any]]
    flags: list[dict[str, Any]]
    rejects: list[dict[str, Any]]
    review_candidates: list[dict[str, Any]]


def status_out(report: StatusReport) -> StatusOut:
    """Convert a status report to its response model."""
    return StatusOut(
        counts=report.counts,
        runs=report.runs,
        flags=report.flags,
        rejects=report.rejects,
        review_candidates=report.review_candidates,
    )
