"""Service settings, read once from the environment at start-up."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict, SettingsError

from ingest_merge.domain.errors import ConfigurationError
from ingest_merge.domain.ranking import RankingWeights

__all__ = ["Settings", "load_settings"]

_MAX_TENANT_LENGTH = 64
_MIN_TOKEN_LENGTH = 16
_JSON_HINT = (
    "A structured setting such as INGEST_TENANT_TOKENS must be valid JSON, "
    'for example {"tenant-id": "a-long-random-token"}'
)


class Settings(BaseSettings):
    """Environment variables with the prefix `INGEST_` become fields of this class."""

    model_config = SettingsConfigDict(env_prefix="INGEST_", frozen=True)

    database_url: SecretStr
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    db_pool_min_size: int = Field(default=1, ge=1, le=100)
    db_pool_max_size: int = Field(default=10, ge=1, le=100)
    db_connect_timeout_seconds: float = Field(default=10.0, gt=0, le=120)
    tenant_tokens: dict[str, SecretStr]
    max_body_bytes: int = Field(default=2_000_000, ge=1_024, le=50_000_000)
    nickname_file: Path | None = None
    rank_risk_weight: float = Field(default=10.0, ge=0)
    rank_gap_weight: float = Field(default=5.0, ge=0)
    rank_never_contacted_bonus: float = Field(default=3.0, ge=0)
    rank_recent_contact_days: int = Field(default=7, ge=0, le=365)
    rank_recent_contact_penalty: float = Field(default=8.0, ge=0)
    rank_consent_unknown_penalty: float = Field(default=6.0, ge=0)
    rank_unusable_phone_penalty: float = Field(default=15.0, ge=0)
    rank_deadline_weight: float = Field(default=20.0, ge=0)
    rank_deadline_window_days: int = Field(default=30, ge=1, le=365)

    @field_validator("tenant_tokens")
    @classmethod
    def _tokens_are_usable(cls, value: dict[str, SecretStr]) -> dict[str, SecretStr]:
        """Require at least one tenant, and tokens long enough to resist guessing."""
        if not value:
            message = "at least one tenant is required"
            raise ValueError(message)
        for tenant, token in value.items():
            if not tenant or len(tenant) > _MAX_TENANT_LENGTH:
                message = "tenant ids must be 1 to 64 characters"
                raise ValueError(message)
            if len(token.get_secret_value()) < _MIN_TOKEN_LENGTH:
                message = f"token of tenant {tenant} is shorter than {_MIN_TOKEN_LENGTH}"
                raise ValueError(message)
        return value

    def ranking_weights(self) -> RankingWeights:
        """Return the worklist weights set in the environment."""
        return RankingWeights(
            risk=self.rank_risk_weight,
            gap=self.rank_gap_weight,
            never_contacted_bonus=self.rank_never_contacted_bonus,
            recent_contact_days=self.rank_recent_contact_days,
            recent_contact_penalty=self.rank_recent_contact_penalty,
            consent_unknown_penalty=self.rank_consent_unknown_penalty,
            unusable_phone_penalty=self.rank_unusable_phone_penalty,
            deadline=self.rank_deadline_weight,
            deadline_window_days=self.rank_deadline_window_days,
        )


def load_settings() -> Settings:
    """Return the settings, or raise `ConfigurationError` naming the bad fields."""
    try:
        settings = Settings()  # type: ignore[call-arg]  # pydantic-settings fills required fields from the environment
    except SettingsError as error:
        # The message names the setting and never its value.
        message = f"Invalid configuration: {error}. {_JSON_HINT}"
        raise ConfigurationError(message) from error
    except ValidationError as error:
        fields = ", ".join(".".join(str(part) for part in item["loc"]) for item in error.errors())
        message = f"Invalid configuration: {fields}"
        raise ConfigurationError(message) from error
    if settings.db_pool_min_size > settings.db_pool_max_size:
        message = (
            "Invalid configuration: db_pool_min_size "
            f"({settings.db_pool_min_size}) exceeds db_pool_max_size ({settings.db_pool_max_size})"
        )
        raise ConfigurationError(message)
    return settings
