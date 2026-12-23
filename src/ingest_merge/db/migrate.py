"""Runs the Alembic revisions at start-up."""

from __future__ import annotations

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, pool, text

__all__ = ["alembic_config", "sqlalchemy_url", "upgrade_to_head"]

# Two instances starting together take turns, so a revision never runs twice.
_LOCK_KEY = 727274


def sqlalchemy_url(database_url: str) -> str:
    """Return the URL with the psycopg 3 driver that SQLAlchemy needs."""
    for prefix in ("postgresql://", "postgres://"):
        if database_url.startswith(prefix):
            return "postgresql+psycopg://" + database_url.removeprefix(prefix)
    return database_url


def alembic_config() -> Config:
    """Return the configuration for the revisions packaged with the service."""
    config = Config()
    config.set_main_option("script_location", "ingest_merge.db:migrations")
    return config


def upgrade_to_head(database_url: str) -> None:
    """Apply every pending revision in one transaction, holding an advisory lock."""
    engine = create_engine(sqlalchemy_url(database_url), poolclass=pool.NullPool)
    try:
        with engine.begin() as connection:
            connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _LOCK_KEY})
            config = alembic_config()
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
    finally:
        engine.dispose()
