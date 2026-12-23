from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

import psycopg
import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, pool, text
from sqlalchemy.engine import make_url

from ingest_merge.db.migrate import alembic_config, sqlalchemy_url, upgrade_to_head
from ingest_merge.db.models import Base

if TYPE_CHECKING:
    from collections.abc import Iterator

TABLES = {
    "gap_deadline",
    "golden_record",
    "source_member",
    "ingest_run",
    "row_flag",
    "rejected_row",
    "review_candidate",
}


@pytest.fixture
def isolated_url(database_url: str) -> Iterator[str]:
    """A database URL whose search path is a schema that exists only for this test."""
    schema = f"mig_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute(f"CREATE SCHEMA {schema}")
        try:
            url = make_url(sqlalchemy_url(database_url)).update_query_dict(
                {"options": f"-csearch_path={schema}"}
            )
            yield url.render_as_string(hide_password=False)
        finally:
            conn.execute(f"DROP SCHEMA {schema} CASCADE")


def _tables(url: str) -> set[str]:
    engine = create_engine(url, poolclass=pool.NullPool)
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def _revision(url: str) -> str | None:
    engine = create_engine(url, poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            return connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    finally:
        engine.dispose()


def test_upgrade_creates_the_schema_at_the_latest_revision(isolated_url: str) -> None:
    upgrade_to_head(isolated_url)
    assert _tables(isolated_url) >= TABLES
    assert _revision(isolated_url) == "0002"


def test_upgrading_twice_applies_nothing_the_second_time(isolated_url: str) -> None:
    upgrade_to_head(isolated_url)
    upgrade_to_head(isolated_url)
    assert _revision(isolated_url) == "0002"


def test_downgrade_removes_everything_the_upgrade_created(isolated_url: str) -> None:
    upgrade_to_head(isolated_url)
    engine = create_engine(isolated_url, poolclass=pool.NullPool)
    try:
        with engine.begin() as connection:
            config = alembic_config()
            config.attributes["connection"] = connection
            command.downgrade(config, "base")
    finally:
        engine.dispose()
    assert not TABLES & _tables(isolated_url)
    assert _revision(isolated_url) is None


def test_revisions_form_one_linear_history() -> None:
    script = ScriptDirectory.from_config(alembic_config())
    assert script.get_heads() == ["0002"]
    assert [r.revision for r in script.walk_revisions()] == ["0002", "0001"]


def test_models_and_revisions_describe_the_same_schema(isolated_url: str) -> None:
    upgrade_to_head(isolated_url)
    engine = create_engine(isolated_url, poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection, opts={"compare_type": True})
            assert compare_metadata(context, Base.metadata) == []
    finally:
        engine.dispose()
