"""Alembic environment: runs revisions on a connection given by the caller or built from the env."""

from __future__ import annotations

import os

from alembic import context
from sqlalchemy import create_engine, pool

from ingest_merge.db.migrate import sqlalchemy_url
from ingest_merge.db.models import Base

config = context.config
target_metadata = Base.metadata


def run_migrations_online() -> None:
    """Run on the connection the application passes in, else on one built from the environment."""
    connection = config.attributes.get("connection")
    if connection is not None:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
        return
    url = sqlalchemy_url(os.environ["INGEST_DATABASE_URL"])
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as cli_connection:
        context.configure(
            connection=cli_connection, target_metadata=target_metadata, compare_type=True
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    message = "Offline mode is not supported; run the migrations against a database"
    raise RuntimeError(message)
run_migrations_online()
