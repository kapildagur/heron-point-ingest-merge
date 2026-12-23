from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ingest_merge.api.app import create_app
from ingest_merge.core.errors import DatabaseUnavailableError
from ingest_merge.settings import load_settings


def test_ready_reports_ok_with_a_live_database(
    monkeypatch: pytest.MonkeyPatch, database_url: str
) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", database_url)
    with TestClient(create_app(load_settings())) as client:
        response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_start_fails_when_the_database_is_unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", "postgresql://u:p@127.0.0.1:1/d")
    monkeypatch.setenv("INGEST_DB_CONNECT_TIMEOUT_SECONDS", "1")
    with (
        pytest.raises(DatabaseUnavailableError, match=r"within 1\.0s"),
        TestClient(create_app(load_settings())),
    ):
        pass


def test_ready_returns_503_when_the_pool_is_closed(
    monkeypatch: pytest.MonkeyPatch, database_url: str
) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", database_url)
    app = create_app(load_settings())
    with TestClient(app) as client:
        assert client.portal is not None
        client.portal.call(app.state.pool.close)
        response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
