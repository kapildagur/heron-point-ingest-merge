from __future__ import annotations

import pytest

from ingest_merge.config import load_settings
from ingest_merge.domain.errors import ConfigurationError

URL = "postgresql://u:p@localhost:5432/d"
TOKENS = '{"heron-point": "unit-test-token-0123456789"}'


def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("INGEST_DATABASE_URL", raising=False)
    with pytest.raises(ConfigurationError, match="database_url"):
        load_settings()


def test_defaults_apply_when_only_the_required_settings_are_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TOKENS)
    settings = load_settings()
    assert settings.log_level == "INFO"
    assert settings.db_pool_max_size == 10


def test_secrets_are_not_shown_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TOKENS)
    text = repr(load_settings())
    assert "u:p" not in text
    assert "unit-test-token" not in text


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
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TOKENS)
    monkeypatch.setenv(name, value)
    with pytest.raises(ConfigurationError, match=name.removeprefix("INGEST_").lower()):
        load_settings()


def test_minimum_pool_size_above_maximum_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TOKENS)
    monkeypatch.setenv("INGEST_DB_POOL_MIN_SIZE", "5")
    monkeypatch.setenv("INGEST_DB_POOL_MAX_SIZE", "2")
    with pytest.raises(ConfigurationError, match="exceeds"):
        load_settings()


@pytest.mark.parametrize(
    "tokens",
    ["{}", '{"heron-point": "short"}', '{"": "unit-test-token-0123456789"}', "not json"],
)
def test_unusable_tenant_tokens_fail_start_up(monkeypatch: pytest.MonkeyPatch, tokens: str) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", tokens)
    with pytest.raises(ConfigurationError, match="tenant_tokens"):
        load_settings()


def test_ranking_weights_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TOKENS)
    monkeypatch.setenv("INGEST_RANK_RISK_WEIGHT", "42")
    assert load_settings().ranking_weights().risk == 42.0


def test_the_nickname_file_defaults_to_the_packaged_list(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", TOKENS)
    assert load_settings().nickname_file is None


def test_a_malformed_tenant_token_setting_explains_the_expected_format(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("INGEST_DATABASE_URL", URL)
    monkeypatch.setenv("INGEST_TENANT_TOKENS", "a-bare-token-without-json")
    with pytest.raises(ConfigurationError, match=r"must be valid JSON.*tenant-id") as raised:
        load_settings()
    assert "a-bare-token-without-json" not in str(raised.value)
