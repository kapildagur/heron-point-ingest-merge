"""Reading the gap deadlines file, and deciding which gaps are urgent."""

from __future__ import annotations

import csv
import datetime as dt
import io
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ingest_merge.domain.errors import InvalidDeadlineFileError
from ingest_merge.domain.models import GapDeadline, UrgentGap

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

__all__ = [
    "MAX_DEADLINE_ROWS",
    "REQUIRED_COLUMNS",
    "ParsedDeadlines",
    "parse_gap_deadlines",
    "split_gaps",
]

REQUIRED_COLUMNS = ("member_key", "measure", "close_by")
MAX_DEADLINE_ROWS = 50_000

_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_MEASURE = re.compile(r"[A-Z0-9][A-Z0-9-]{0,15}")
_SLASH_DATE = re.compile(r"\d{4}/\d{2}/\d{2}")


@dataclass(frozen=True, slots=True)
class ParsedDeadlines:
    """The readable rows of a file, one per member and measure, and the rows that were refused."""

    received: int
    rows: tuple[GapDeadline, ...]
    rejects: tuple[tuple[int, str], ...]


def _close_by(raw: str) -> dt.date | None:
    """Read `YYYY-MM-DD`, or the year-first `YYYY/MM/DD`, which is just as unambiguous."""
    text = raw.strip()
    if _SLASH_DATE.fullmatch(text):
        text = text.replace("/", "-")
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def parse_gap_deadlines(text: str) -> ParsedDeadlines:
    """Parse the CSV, or raise `InvalidDeadlineFileError` when the file itself is unusable."""
    reader = csv.DictReader(io.StringIO(text))
    columns = {name.strip() for name in reader.fieldnames or []}
    if not set(REQUIRED_COLUMNS) <= columns:
        message = "The file needs the columns " + ", ".join(REQUIRED_COLUMNS)
        raise InvalidDeadlineFileError(message)
    kept: dict[tuple[str, str], GapDeadline] = {}
    rejects: list[tuple[int, str]] = []
    received = 0
    for number, raw in enumerate(reader, start=1):
        received = number
        if number > MAX_DEADLINE_ROWS:
            message = f"The file has more than {MAX_DEADLINE_ROWS} rows"
            raise InvalidDeadlineFileError(message)
        row = {(k or "").strip(): (v or "").strip() for k, v in raw.items()}
        close_by = _close_by(row.get("close_by", ""))
        if not _KEY.fullmatch(row.get("member_key", "")):
            rejects.append((number, "invalid_member_key"))
        elif not _MEASURE.fullmatch(row.get("measure", "")):
            rejects.append((number, "invalid_measure"))
        elif close_by is None:
            rejects.append((number, "invalid_close_by"))
        else:
            kept[(row["member_key"], row["measure"])] = GapDeadline(
                row["member_key"], row["measure"], close_by
            )
    return ParsedDeadlines(received, tuple(kept.values()), tuple(rejects))


def split_gaps(
    open_gaps: Iterable[str],
    deadlines: Mapping[str, dt.date],
    as_of: dt.date,
    window_days: int,
) -> tuple[tuple[UrgentGap, ...], tuple[UrgentGap, ...]]:
    """Return the urgent gaps and the overdue gaps among the open gaps.

    A gap is urgent when its deadline is 0 to `window_days - 1` days after `as_of`. A deadline for
    a gap that is not open counts for nothing, and so does a deadline in the past.
    """
    urgent: list[UrgentGap] = []
    overdue: list[UrgentGap] = []
    for measure in sorted(set(open_gaps)):
        close_by = deadlines.get(measure)
        if close_by is None:
            continue
        days_left = (close_by - as_of).days
        if days_left < 0:
            overdue.append(UrgentGap(measure, close_by, days_left))
        elif days_left < window_days:
            urgent.append(UrgentGap(measure, close_by, days_left))
    order = lambda gap: (gap.close_by, gap.measure)  # noqa: E731
    return tuple(sorted(urgent, key=order)), tuple(sorted(overdue, key=order))
