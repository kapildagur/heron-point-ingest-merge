"""The response model of the deadlines endpoint."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from ingest_merge.schemas.examples import DEADLINE_LOAD_EXAMPLE

if TYPE_CHECKING:
    from ingest_merge.domain.models import DeadlineLoad

__all__ = ["DeadlineLoadOut", "RejectedDeadlineOut", "deadline_load_out"]


class RejectedDeadlineOut(BaseModel):
    """A row that was refused, with its reason and none of its content."""

    row: int = Field(description="Position of the row in the file, from 1 after the header.")
    reason: str = Field(
        description="`invalid_member_key`, `invalid_measure` or `invalid_close_by`."
    )


class DeadlineLoadOut(BaseModel):
    """What loading a deadlines file did."""

    model_config = ConfigDict(json_schema_extra={"examples": [DEADLINE_LOAD_EXAMPLE]})

    received: int = Field(description="Data rows in the file.")
    inserted: int = Field(description="Deadlines stored for the first time.")
    updated: int = Field(description="Deadlines whose date changed.")
    unchanged: int = Field(description="Deadlines already stored with the same date.")
    rejected: int = Field(description="Rows that could not be read.")
    unknown_members: int = Field(
        description="Members in the file that are not stored yet. Their deadlines are kept."
    )
    rejects: list[RejectedDeadlineOut] = Field(description="The rejected rows and their reasons.")


def deadline_load_out(result: DeadlineLoad) -> DeadlineLoadOut:
    """Convert a load outcome to its response model."""
    return DeadlineLoadOut(
        received=result.received,
        inserted=result.counts.inserted,
        updated=result.counts.updated,
        unchanged=result.counts.unchanged,
        rejected=len(result.rejects),
        unknown_members=result.counts.unknown_members,
        rejects=[RejectedDeadlineOut(row=row, reason=reason) for row, reason in result.rejects],
    )
