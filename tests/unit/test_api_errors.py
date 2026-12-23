from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

import pytest
from fastapi.testclient import TestClient

from ingest_merge.config import load_settings
from ingest_merge.dependencies import get_ingest_service, get_member_service
from ingest_merge.domain.errors import DatabaseUnavailableError, MemberNotFoundError
from ingest_merge.main import create_app
from ingest_merge.schemas.examples import PROBLEM_EXAMPLES

if TYPE_CHECKING:
    from fastapi import FastAPI
    from httpx2 import Response

AUTH = {"Authorization": "Bearer unit-test-token-0123456789"}


class _Raises:
    """A member service that raises the given error on every call."""

    def __init__(self, error: Exception) -> None:
        self._error = error

    async def lookup(self, *_args: Any) -> None:
        raise self._error


@pytest.fixture
def app(service_env: pytest.MonkeyPatch) -> FastAPI:
    return create_app(load_settings())


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    # No `with` block, so the lifespan and the database are not started.
    return TestClient(app, raise_server_exceptions=False)


def _override(app: FastAPI, error: Exception) -> None:
    app.dependency_overrides[get_member_service] = lambda: _Raises(error)


def test_a_missing_member_is_a_problem_document(app: FastAPI, client: TestClient) -> None:
    _override(app, MemberNotFoundError("No member with that key"))
    response = client.post("/v1/members/lookup", json={"member_key": "A-1"}, headers=AUTH)
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Member not found",
        "status": 404,
        "detail": "No member with that key",
    }


def test_a_validation_error_does_not_echo_the_input(app: FastAPI, client: TestClient) -> None:
    _override(app, RuntimeError("never reached"))
    response = client.post("/v1/members/lookup", json={"member_key": "secret value!"}, headers=AUTH)
    assert response.status_code == 422
    assert "secret value" not in response.text
    assert response.json()["errors"][0]["loc"] == ["body", "member_key"]


def test_an_unexpected_error_is_a_500_problem_without_detail(
    app: FastAPI, client: TestClient
) -> None:
    _override(app, RuntimeError("password=hunter2"))
    response = client.post("/v1/members/lookup", json={"member_key": "A-1"}, headers=AUTH)
    assert response.status_code == 500
    assert response.json() == {"type": "about:blank", "title": "Internal error", "status": 500}
    assert "hunter2" not in response.text


def test_a_refused_credential_is_a_problem_with_a_challenge(client: TestClient) -> None:
    response = client.post("/v1/members/lookup", json={"member_key": "A-1"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.headers["content-type"] == "application/problem+json"


def test_every_response_carries_a_request_id(client: TestClient) -> None:
    first = client.get("/health/live").headers["x-request-id"]
    second = client.get("/health/live").headers["x-request-id"]
    assert re.fullmatch(r"[0-9a-f]{32}", first)
    assert first != second


def test_a_safe_incoming_request_id_is_kept(client: TestClient) -> None:
    response = client.get("/health/live", headers={"X-Request-ID": "trace-1234.abcd"})
    assert response.headers["x-request-id"] == "trace-1234.abcd"


@pytest.mark.parametrize(
    "unsafe", ["short", "has space in it", "<script>alert(1)</script>", "x" * 65]
)
def test_an_unsafe_incoming_request_id_is_replaced(client: TestClient, unsafe: str) -> None:
    response = client.get("/health/live", headers={"X-Request-ID": unsafe})
    assert response.headers["x-request-id"] != unsafe
    assert re.fullmatch(r"[0-9a-f]{32}", response.headers["x-request-id"])


def test_an_unknown_route_is_a_problem_document(client: TestClient) -> None:
    response = client.get("/nowhere")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


def _lookup(client: TestClient, key: str = "SYN-M-000000") -> Response:
    return client.post("/v1/members/lookup", json={"member_key": key}, headers=AUTH)


def _real_error(client: TestClient, app: FastAPI, status: int) -> Response:
    """Trigger the error for real and return the response the service sends."""
    app.dependency_overrides[get_ingest_service] = object
    if status == 401:
        return client.post("/v1/members/lookup", json={"member_key": "A-1"})
    if status == 404:
        _override(app, MemberNotFoundError("No member with that key"))
        return _lookup(client)
    if status == 413:
        return client.post(
            "/v1/ingest/pages",
            content=b" " * 2_000_001,
            headers={**AUTH, "Content-Type": "application/json"},
        )
    if status == 422:
        return client.post("/v1/ingest/pages", json={"page": 1, "data": []}, headers=AUTH)
    if status == 500:
        _override(app, RuntimeError("secret"))
        return _lookup(client)
    _override(app, DatabaseUnavailableError("Database check failed"))
    return _lookup(client)


@pytest.mark.parametrize("status", sorted(PROBLEM_EXAMPLES))
def test_every_documented_error_example_matches_the_real_response(
    app: FastAPI, client: TestClient, status: int
) -> None:
    response = _real_error(client, app, status)
    assert response.status_code == status
    assert response.json() == PROBLEM_EXAMPLES[status]
