from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ingest_merge.config import load_settings
from ingest_merge.dependencies import get_member_service
from ingest_merge.domain.models import StatusReport
from ingest_merge.main import create_app

TOKEN = "unit-test-token-0123456789"


class _StubService:
    async def status(self, tenant: str) -> StatusReport:
        return StatusReport(
            counts={"golden_records": 1},
            runs=[],
            flags=[],
            rejects=[{"run_id": 1, "row_index": 0, "reason": "<script>alert(1)</script>"}],
            review_candidates=[],
        )


@pytest.mark.usefixtures("service_env")
def test_the_status_page_escapes_every_value() -> None:
    app = create_app(load_settings())
    app.dependency_overrides[get_member_service] = _StubService
    client = TestClient(app)
    response = client.get("/admin/status", auth=("heron-point", TOKEN))
    assert response.status_code == 200
    assert "<script>" not in response.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in response.text


@pytest.mark.usefixtures("service_env")
def test_the_status_page_is_html_with_a_language_and_a_viewport() -> None:
    app = create_app(load_settings())
    app.dependency_overrides[get_member_service] = _StubService
    response = TestClient(app).get("/admin/status", auth=("heron-point", TOKEN))
    assert response.headers["content-type"].startswith("text/html")
    assert '<html lang="en">' in response.text
    assert 'name="viewport"' in response.text
