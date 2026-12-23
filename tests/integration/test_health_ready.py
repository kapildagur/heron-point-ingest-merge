from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine

from ingest_merge.config import load_settings
from ingest_merge.domain.errors import DatabaseUnavailableError
from ingest_merge.main import create_app
from tests.conftest import TENANT_TOKENS


def test_ready_reports_ok_with_a_live_database(
    monkeypatch: pytest.MonkeyPatch, database_url: str
) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", database_url)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TENANT_TOKENS)
    with TestClient(create_app(load_settings())) as client:
        response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_start_fails_when_the_database_is_unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", "postgresql://u:p@127.0.0.1:1/d")
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TENANT_TOKENS)
    monkeypatch.setenv("INGEST_DB_CONNECT_TIMEOUT_SECONDS", "1")
    with (
        pytest.raises(DatabaseUnavailableError, match=r"within 1\.0s"),
        TestClient(create_app(load_settings())),
    ):
        pass


def test_ready_returns_503_when_the_database_stops_answering(
    monkeypatch: pytest.MonkeyPatch, database_url: str
) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", database_url)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TENANT_TOKENS)
    app = create_app(load_settings())
    with TestClient(app) as client:
        # The same app, now pointed at a port where nothing listens.
        app.state.engine = create_async_engine("postgresql+psycopg://u:p@127.0.0.1:1/d")
        response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
