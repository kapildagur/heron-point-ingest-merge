"""The request and response models of the ingest endpoint."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING, Any, cast

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from ingest_merge.domain.page import MAX_ROWS_PER_PAGE
from ingest_merge.schemas.examples import INGEST_PAGE_EXAMPLES, RUN_EXAMPLE

if TYPE_CHECKING:
    from pydantic.fields import FieldInfo

    from ingest_merge.domain.models import RunSummary

__all__ = ["MemberRowIn", "PageIn", "RunOut", "run_out"]


def _raw(kinds: list[str], description: str, example: JsonValue) -> FieldInfo:
    """Describe a row field whose value is read leniently.

    A bad value in one row must not refuse the page: the row is kept, the field is cleared and
    the row is flagged. The JSON type therefore documents what a source should send, and the
    model accepts any value.
    """
    return cast(
        "FieldInfo",
        Field(
            default=None,
            description=description,
            json_schema_extra={"type": cast("JsonValue", kinds), "examples": [example]},
        ),
    )


class MemberRowIn(BaseModel):
    """One member row of an export page, in the shape of the source API's member list."""

    model_config = ConfigDict(extra="ignore")

    member_key: Any = _raw(
        ["string", "null"],
        "The key the source gave the member. Required: a row without a usable key (1 to 64 "
        "letters, digits, dots, underscores or hyphens) is rejected and recorded, and the "
        "rest of the page is kept.",
        "SYN-M-812682",
    )
    first_name: Any = _raw(["string", "null"], "First name, at most 100 characters.", "Michael")
    last_name: Any = _raw(["string", "null"], "Last name, at most 100 characters.", "Prewitt")
    sex: Any = _raw(["string", "null"], "Sex as the source records it, such as M or F.", "M")
    birth_year: Any = _raw(
        ["integer", "null"],
        "Four digit year of birth. An unreadable year is cleared and the row is flagged.",
        1949,
    )
    preferred_language: Any = _raw(["string", "null"], "Language code, such as en or es.", "es")
    phone: Any = _raw(
        ["string", "null"],
        "Phone number in any format, kept as ten digits. A number that is blank, too short or "
        "all zeros is cleared and the row is flagged.",
        "(414) 555-0178",
    )
    care_manager: Any = _raw(
        ["string", "null"], "The care manager who owns the member.", "Engström K."
    )
    risk_level: Any = _raw(
        ["string", "null"], "Low, Moderate, High or Very High, in any letter case.", "Moderate"
    )
    open_gaps: Any = _raw(
        ["array", "null"],
        "Quality measure codes with an open care gap: BCS-E, COL-E or CBP.",
        ["CBP"],
    )
    last_contact_at: Any = _raw(
        ["string", "null"],
        "Time of the most recent logged outreach, in ISO 8601.",
        "2026-12-03T22:38:00Z",
    )
    last_contact_outcome: Any = _raw(
        ["string", "null"],
        "Outcome of that outreach: reached, voicemail, no_answer or wrong_number.",
        "voicemail",
    )
    outreach_opt_out: Any = _raw(
        ["string", "integer", "boolean", "null"],
        "Consent. Y, yes, TRUE or 1 mean opted out. N, no, FALSE or 0 mean not opted out. "
        "Blank means no choice is recorded, and consent is then unknown.",
        "yes",
    )
    deceased_date: Any = _raw(
        ["string", "null"],
        "Date of death, if reported. A member with a value is never contacted, even when the "
        "value cannot be read.",
        "2026-12-10",
    )


class PageIn(BaseModel):
    """One page of the member export, as the source API returns it."""

    model_config = ConfigDict(
        extra="ignore", json_schema_extra={"examples": [INGEST_PAGE_EXAMPLES["clean"]["value"]]}
    )

    snapshot_date: dt.date = Field(
        description="The date the source produced the list. It stands in for the update time of "
        "every row: a page with an older snapshot date never overwrites a newer one.",
        examples=["2026-12-15"],
    )
    page: int | None = Field(default=None, ge=1, description="Page number.", examples=[1])
    page_size: int | None = Field(default=None, ge=1, description="Rows per page.", examples=[25])
    total_pages: int | None = Field(default=None, ge=1, description="Pages in the list.")
    next_page: str | None = Field(default=None, description="Link to the next page, if any.")
    data: list[MemberRowIn] = Field(
        max_length=MAX_ROWS_PER_PAGE,
        description=f"The member rows, at most {MAX_ROWS_PER_PAGE} per page.",
    )


class RunOut(BaseModel):
    """The counts of one ingest run."""

    model_config = ConfigDict(json_schema_extra={"examples": [RUN_EXAMPLE]})

    run_id: int = Field(description="Id of the ingest run.")
    replay: bool = Field(description="True when a page with identical content was ingested before.")
    received: int = Field(description="Rows in the page.")
    inserted: int = Field(description="Rows stored for the first time.")
    updated: int = Field(description="Rows that replaced older values.")
    unchanged: int = Field(description="Rows that changed nothing, including replays.")
    flagged: int = Field(description="Rows kept with at least one data quality flag.")
    rejected: int = Field(description="Rows without a usable member key, recorded and skipped.")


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
