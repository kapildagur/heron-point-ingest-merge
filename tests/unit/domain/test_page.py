from __future__ import annotations

import datetime as dt

import pytest

from ingest_merge.domain.errors import InvalidPageError
from ingest_merge.domain.page import MAX_ROWS_PER_PAGE, parse_page


def test_a_page_has_its_date_number_rows_and_hash() -> None:
    page = parse_page({"snapshot_date": "2026-12-15", "page": 3, "data": [{"a": 1}]})
    assert page.snapshot_date == dt.date(2026, 12, 15)
    assert page.page == 3
    assert page.rows == [{"a": 1}]
    assert len(page.content_hash) == 64


def test_the_same_content_in_another_key_order_has_the_same_hash() -> None:
    first = parse_page({"snapshot_date": "2026-12-15", "data": [{"a": 1, "b": 2}]})
    second = parse_page({"data": [{"b": 2, "a": 1}], "snapshot_date": "2026-12-15"})
    assert first.content_hash == second.content_hash


def test_different_content_has_a_different_hash() -> None:
    first = parse_page({"snapshot_date": "2026-12-15", "data": [{"a": 1}]})
    second = parse_page({"snapshot_date": "2026-12-15", "data": [{"a": 2}]})
    assert first.content_hash != second.content_hash


@pytest.mark.parametrize("page", ["x", True, 7.5])
def test_a_page_number_that_is_not_an_integer_is_ignored(page: object) -> None:
    assert parse_page({"snapshot_date": "2026-12-15", "page": page, "data": []}).page is None


@pytest.mark.parametrize(
    ("document", "fragment"),
    [
        ([], "JSON object"),
        ("text", "JSON object"),
        ({"data": []}, "snapshot_date"),
        ({"snapshot_date": "15/12/2026", "data": []}, "snapshot_date"),
        ({"snapshot_date": "2026-12-15"}, "data list"),
        ({"snapshot_date": "2026-12-15", "data": "rows"}, "data list"),
        ({"snapshot_date": "2026-12-15", "data": [{}] * (MAX_ROWS_PER_PAGE + 1)}, "limit"),
    ],
)
def test_an_unusable_page_is_refused_with_the_reason(document: object, fragment: str) -> None:
    with pytest.raises(InvalidPageError, match=fragment):
        parse_page(document)


def test_a_page_at_the_row_limit_is_accepted() -> None:
    page = parse_page({"snapshot_date": "2026-12-15", "data": [{}] * MAX_ROWS_PER_PAGE})
    assert len(page.rows) == MAX_ROWS_PER_PAGE
