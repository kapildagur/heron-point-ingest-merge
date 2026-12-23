"""Reads the reference data files at start-up."""

from __future__ import annotations

import csv
import io
from importlib import resources
from typing import TYPE_CHECKING

from ingest_merge.domain.errors import ReferenceDataError
from ingest_merge.domain.nicknames import NicknameDirectory

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["load_nicknames"]

_PACKAGED = "nicknames.csv"


def load_nicknames(path: Path | None = None) -> NicknameDirectory:
    """Return the directory from `path`, or from the packaged list when no path is given.

    Raises `ReferenceDataError` naming the file, and the row when a row is invalid.
    """
    label = str(path) if path else _PACKAGED
    try:
        if path:
            text = path.read_text(encoding="utf-8")
        else:
            text = resources.files("ingest_merge.data").joinpath(_PACKAGED).read_text("utf-8")
    except OSError as error:
        message = f"Cannot read the nickname file {label}: {error.strerror or error}"
        raise ReferenceDataError(message) from error
    rows = [
        row
        for row in csv.reader(io.StringIO(text))
        if row and any(cell.strip() for cell in row) and not row[0].lstrip().startswith("#")
    ]
    try:
        return NicknameDirectory.from_rows(rows)
    except ReferenceDataError as error:
        message = f"Invalid nickname file {label}, {error}"
        raise ReferenceDataError(message) from error
