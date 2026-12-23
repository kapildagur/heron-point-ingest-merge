from __future__ import annotations

import pytest

from ingest_merge.core.errors import ConfigurationError
from ingest_merge.settings import load_settings

URL = "postgresql://u:p@localhost:5432/d"


def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("INGEST_DATABASE_URL", raising=False)
    with pytest.raises(ConfigurationError, match="database_url"):
        load_settings()


def test_defaults_apply_when_only_the_url_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    settings = load_settings()
    assert settings.log_level == "INFO"
    assert settings.db_pool_max_size == 10


def test_secret_is_not_shown_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    assert "u:p" not in repr(load_settings())


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("INGEST_LOG_LEVEL", "LOUD"),
        ("INGEST_DB_POOL_MIN_SIZE", "0"),
        ("INGEST_DB_POOL_MAX_SIZE", "101"),
        ("INGEST_DB_CONNECT_TIMEOUT_SECONDS", "0"),
    ],
)
def test_out_of_range_value_names_the_field(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    monkeypatch.setenv(name, value)
    with pytest.raises(ConfigurationError, match=name.removeprefix("INGEST_").lower()):
        load_settings()


def test_minimum_pool_size_above_maximum_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    monkeypatch.setenv("INGEST_DB_POOL_MIN_SIZE", "5")
    monkeypatch.setenv("INGEST_DB_POOL_MAX_SIZE", "2")
    with pytest.raises(ConfigurationError, match="exceeds"):
        load_settings()
