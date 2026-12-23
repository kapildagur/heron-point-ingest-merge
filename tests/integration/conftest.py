from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import pytest
from fastapi.testclient import TestClient

from ingest_merge.config import load_settings
from ingest_merge.main import create_app

if TYPE_CHECKING:
    from collections.abc import Iterator


@dataclass
class Api:
    """A running app with two tenants; calls default to the first tenant."""

    client: TestClient
    tenant: str
    headers: dict[str, str]
    other_tenant: str
    other_headers: dict[str, str]
    token: str

    def ingest(self, document: dict[str, Any], *, other: bool = False) -> dict[str, Any]:
        headers = self.other_headers if other else self.headers
        response = self.client.post("/v1/ingest/pages", json=document, headers=headers)
        assert response.status_code == 200, response.text
        return dict(response.json())

    def lookup(self, key: str, *, other: bool = False) -> Any:
        headers = self.other_headers if other else self.headers
        return self.client.post("/v1/members/lookup", json={"member_key": key}, headers=headers)

    def worklist(self, care_manager: str, limit: int = 20) -> list[dict[str, Any]]:
        response = self.client.get(
            f"/v1/care-managers/{care_manager}/worklist",
            params={"limit": limit},
            headers=self.headers,
        )
        assert response.status_code == 200, response.text
        return list(response.json())


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch, database_url: str) -> Iterator[Api]:
    suffix = uuid.uuid4().hex[:10]
    tenant, other = f"t-{suffix}", f"o-{suffix}"
    token, other_token = f"token-{uuid.uuid4().hex}", f"token-{uuid.uuid4().hex}"
    monkeypatch.setenv("INGEST_DATABASE_URL", database_url)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", json.dumps({tenant: token, other: other_token}))
    with TestClient(create_app(load_settings())) as client:
        yield Api(
            client=client,
            tenant=tenant,
            headers={"Authorization": f"Bearer {token}"},
            other_tenant=other,
            other_headers={"Authorization": f"Bearer {other_token}"},
            token=token,
        )
