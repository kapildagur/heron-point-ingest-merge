from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from ingest_merge.config import load_settings
from ingest_merge.domain.errors import ReferenceDataError
from ingest_merge.main import create_app
from ingest_merge.reference_data import load_nicknames

if TYPE_CHECKING:
    from pathlib import Path


def test_the_packaged_directory_covers_the_sample_pairs() -> None:
    names = load_nicknames()
    assert names.equivalent("Michael", "Mike")
    assert names.equivalent("Kate", "Katherine")
    assert names.equivalent("Lupe", "Guadalupe")
    assert not names.equivalent("Alexander", "Alejandro")
    assert len(names) >= 40


def test_a_directory_file_can_replace_the_packaged_one(tmp_path: Path) -> None:
    path = tmp_path / "names.csv"
    path.write_text("Zebulon,Zeb\n", encoding="utf-8")
    names = load_nicknames(path)
    assert names.equivalent("Zebulon", "Zeb")
    assert not names.equivalent("Michael", "Mike")


def test_a_missing_directory_file_stops_the_start_and_names_the_path(tmp_path: Path) -> None:
    path = tmp_path / "missing.csv"
    with pytest.raises(ReferenceDataError, match=r"missing\.csv"):
        load_nicknames(path)


def test_a_bad_row_names_the_file_and_the_row(tmp_path: Path) -> None:
    path = tmp_path / "names.csv"
    path.write_text("Zebulon,Zeb\nLonely\n", encoding="utf-8")
    with pytest.raises(ReferenceDataError, match=r"names\.csv.*row 2"):
        load_nicknames(path)


def test_comments_and_blank_lines_in_the_file_are_ignored(tmp_path: Path) -> None:
    path = tmp_path / "names.csv"
    path.write_text("# a note\n\nZebulon,Zeb\n  \n# another\nOrlando,Orly\n", encoding="utf-8")
    assert len(load_nicknames(path)) == 2


def test_the_app_refuses_to_start_with_a_bad_nickname_file(
    service_env: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "names.csv"
    path.write_text("Lonely\n", encoding="utf-8")
    service_env.setenv("INGEST_NICKNAME_FILE", str(path))
    with pytest.raises(ReferenceDataError, match="Invalid nickname file"):
        create_app(load_settings())
