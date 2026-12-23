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


TENANT_TOKENS = '{"heron-point": "unit-test-token-0123456789"}'


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio only."""
    return "asyncio"


@pytest.fixture
def service_env(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    """Set the required settings that need no database."""
    monkeypatch.setenv("INGEST_DATABASE_URL", "postgresql://u:p@127.0.0.1:1/d")
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TENANT_TOKENS)
    return monkeypatch


@pytest.fixture
def database_url() -> str:
    """The database for integration and end-to-end tests; the test fails when it is not set."""
    url = os.environ.get("INGEST_DATABASE_URL")
    if not url:
        pytest.fail("INGEST_DATABASE_URL is not set; run `docker compose up -d db` first")
    return url
