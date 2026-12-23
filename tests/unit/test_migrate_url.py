from __future__ import annotations

import pytest

from ingest_merge.db.migrate import sqlalchemy_url


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("postgresql://u:p@h:5432/d", "postgresql+psycopg://u:p@h:5432/d"),
        ("postgres://u:p@h/d", "postgresql+psycopg://u:p@h/d"),
        ("postgresql+psycopg://u:p@h/d", "postgresql+psycopg://u:p@h/d"),
    ],
)
def test_the_url_is_given_the_psycopg_driver(given: str, expected: str) -> None:
    assert sqlalchemy_url(given) == expected
