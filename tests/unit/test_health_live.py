from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi.testclient import TestClient

from ingest_merge.api.app import create_app
from ingest_merge.settings import load_settings

if TYPE_CHECKING:
    import pytest


def test_liveness_needs_no_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", "postgresql://u:p@127.0.0.1:1/d")
    # No `with` block, so the lifespan (and the database) is not started.
    client = TestClient(create_app(load_settings()))
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
