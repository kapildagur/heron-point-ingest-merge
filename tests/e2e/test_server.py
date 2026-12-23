from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from typing import TYPE_CHECKING

import httpx2 as httpx
import pytest

from tests.conftest import TENANT_TOKENS

if TYPE_CHECKING:
    from collections.abc import Iterator


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def server_url(database_url: str) -> Iterator[str]:
    port = _free_port()
    env = {
        **os.environ,
        "INGEST_DATABASE_URL": database_url,
        "INGEST_TENANT_TOKENS": TENANT_TOKENS,
    }
    process = subprocess.Popen(  # noqa: S603  # fixed argument list, no shell
        [
            sys.executable,
            "-m",
            "uvicorn",
            "ingest_merge.main:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        env=env,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            try:
                if httpx.get(f"{url}/health/live", timeout=1).status_code == 200:
                    break
            except httpx.TransportError:
                time.sleep(0.2)
        else:
            pytest.fail("server did not start within 20 seconds")
        yield url
    finally:
        process.terminate()
        process.wait(timeout=10)


def test_server_answers_readiness_over_the_network(server_url: str) -> None:
    response = httpx.get(f"{server_url}/health/ready", timeout=5)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
