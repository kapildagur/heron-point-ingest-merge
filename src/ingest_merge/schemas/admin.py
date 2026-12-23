"""The status response model."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from ingest_merge.schemas.examples import STATUS_EXAMPLE

if TYPE_CHECKING:
    from ingest_merge.domain.models import StatusReport

__all__ = [
    "CountsOut",
    "FlagCount",
    "RejectOut",
    "ReviewCandidateOut",
    "RunRow",
    "StatusOut",
    "status_out",
]


class CountsOut(BaseModel):
    """Record counts of the tenant."""

    source_members: int = Field(description="Stored export rows.")
    golden_records: int = Field(description="Merged records, one per person.")
    do_not_contact: int = Field(description="Records that must not be contacted.")
    consent_unknown: int = Field(description="Contactable records with no recorded consent.")
    review_candidates: int = Field(description="Pairs that nearly match and wait for review.")


class RunRow(BaseModel):
    """One ingest run."""

    id: int = Field(description="Run id.")
    page: int | None = Field(description="Page number from the export.")
    snapshot_date: dt.date = Field(description="Snapshot date of the page.")
    replay: bool = Field(description="True when the page content was ingested before.")
    received: int = Field(description="Rows in the page.")
    inserted: int = Field(description="Rows stored for the first time.")
    updated: int = Field(description="Rows that replaced older values.")
    unchanged: int = Field(description="Rows that changed nothing.")
    flagged: int = Field(description="Rows kept with a data quality flag.")
    rejected: int = Field(description="Rows rejected for lack of a usable key.")
    started_at: dt.datetime = Field(description="When the run started.")


class FlagCount(BaseModel):
    """How many stored members carry one data quality flag."""

    flag: str = Field(description="The flag, such as `invalid_phone`.")
    members: int = Field(description="Members that carry it now.")


class RejectOut(BaseModel):
    """A row that was rejected. It holds the reason and no member data."""

    run_id: int = Field(description="The run that rejected it.")
    row_index: int = Field(description="Position of the row in the page, from 0.")
    reason: str = Field(description="Why it was rejected.")


class ReviewCandidateOut(BaseModel):
    """Two members that nearly match and were not merged."""

    member_key_a: str = Field(description="First source key.")
    member_key_b: str = Field(description="Second source key.")
    reason: str = Field(description="Why they were not merged.")


class StatusOut(BaseModel):
    """What the status view shows for one tenant."""

    model_config = ConfigDict(json_schema_extra={"examples": [STATUS_EXAMPLE]})

    counts: CountsOut = Field(description="Record counts.")
    runs: list[RunRow] = Field(description="The 20 most recent ingest runs.")
    flags: list[FlagCount] = Field(description="Data quality flags by kind.")
    rejects: list[RejectOut] = Field(description="The most recent rejected rows.")
    review_candidates: list[ReviewCandidateOut] = Field(description="Pairs waiting for review.")


def status_out(report: StatusReport) -> StatusOut:
    """Convert a status report to its response model."""
    return StatusOut.model_validate(
        {
            "counts": report.counts,
            "runs": report.runs,
            "flags": report.flags,
            "rejects": report.rejects,
            "review_candidates": report.review_candidates,
        }
    )
