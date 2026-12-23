"""Shared fixtures and the level marker taken from each test's directory."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterable


def pytest_collection_modifyitems(items: Iterable[pytest.Item]) -> None:
    """Mark each test as unit, integration or e2e from its directory."""
    for item in items:
        for level in ("unit", "integration", "e2e"):
            if f"/tests/{level}/" in str(item.path).replace(os.sep, "/"):
                item.add_marker(getattr(pytest.mark, level))


@pytest.fixture
def database_url() -> str:
    """The database for integration and end-to-end tests; the test fails when it is not set."""
    url = os.environ.get("INGEST_DATABASE_URL")
    if not url:
        pytest.fail("INGEST_DATABASE_URL is not set; run `docker compose up -d db` first")
    return url
