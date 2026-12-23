# ADR-0011: Use SQLAlchemy async models with Alembic autogenerate

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

The schema and the queries should be checked by tools and not only by running them. SQLAlchemy
2.0 with its async engine is the standard persistence stack for a FastAPI service on PostgreSQL,
and Alembic generates revisions from its models.

## Options considered

1. psycopg with SQL strings. Few dependencies, and every query is an unchecked string.
2. SQLAlchemy Core with hand-built `Table` objects. Typed statements, but no declarative models.
3. SQLAlchemy 2.0 declarative models with typed `Mapped` columns, statements built with
   `select` and `insert`, and one `AsyncSession` per unit of work.
4. SQLModel, which adds a layer over SQLAlchemy and Pydantic.

## Decision

Use option 3. The models in `db/models.py` are the single description of the schema.
Repositories build statements with the expression language, run them through the session, and
convert rows to the frozen dataclasses of the domain. The ORM identity map and lazy loading are
not used. Alembic reads the model metadata, so `alembic revision --autogenerate` proposes each
revision and a person reviews it. A test compares the metadata with the migrated database and
fails on any difference.

## Consequences

SQLAlchemy is a runtime dependency and owns the connection pool. Queries are checked by the
type checker and composed from parts. The upsert with its snapshot guard is
`insert(...).on_conflict_do_update(...)`. Revisions are reversible, and the migration tests
apply each one up and down.

## Related requirements

NFR-04, NFR-07, ING-02, ING-07.
