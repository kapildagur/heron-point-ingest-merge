"""Validation of one export page document and its content hash."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from dataclasses import dataclass

from ingest_merge.domain.errors import InvalidPageError

__all__ = ["MAX_ROWS_PER_PAGE", "Page", "parse_page"]

MAX_ROWS_PER_PAGE = 500


@dataclass(frozen=True, slots=True)
class Page:
    """An export page: its snapshot date, its page number, its rows and its content hash."""

    snapshot_date: dt.date
    page: int | None
    rows: list[object]
    content_hash: str


def parse_page(document: object) -> Page:
    """Return the page, or raise `InvalidPageError` naming what is wrong."""
    if not isinstance(document, dict):
        message = "Page document must be a JSON object"
        raise InvalidPageError(message)
    raw_date = document.get("snapshot_date")
    try:
        snapshot_date = dt.date.fromisoformat(str(raw_date))
    except ValueError as error:
        message = "Page document needs a snapshot_date in YYYY-MM-DD form"
        raise InvalidPageError(message) from error
    rows = document.get("data")
    if not isinstance(rows, list):
        message = "Page document needs a data list"
        raise InvalidPageError(message)
    if len(rows) > MAX_ROWS_PER_PAGE:
        message = f"Page has {len(rows)} rows; the limit is {MAX_ROWS_PER_PAGE}"
        raise InvalidPageError(message)
    page = document.get("page")
    digest = hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()
    return Page(
        snapshot_date=snapshot_date,
        page=page if isinstance(page, int) and not isinstance(page, bool) else None,
        rows=rows,
        content_hash=digest,
    )
