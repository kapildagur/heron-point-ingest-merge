from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ingest_merge.config import load_settings
from ingest_merge.main import create_app


@pytest.mark.usefixtures("service_env")
def test_liveness_needs_no_database() -> None:
    # No `with` block, so the lifespan (and the database) is not started.
    client = TestClient(create_app(load_settings()))
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
