"""Service settings, read once from the environment at start-up."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from ingest_merge.core.errors import ConfigurationError

__all__ = ["Settings", "load_settings"]


class Settings(BaseSettings):
    """Environment variables with the prefix `INGEST_` become fields of this class."""

    model_config = SettingsConfigDict(env_prefix="INGEST_", frozen=True)

    database_url: SecretStr
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    db_pool_min_size: int = Field(default=1, ge=1, le=100)
    db_pool_max_size: int = Field(default=10, ge=1, le=100)
    db_connect_timeout_seconds: float = Field(default=10.0, gt=0, le=120)


def load_settings() -> Settings:
    """Return the settings, or raise `ConfigurationError` naming the bad fields."""
    try:
        settings = Settings()  # type: ignore[call-arg]  # pydantic-settings fills required fields from the environment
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
