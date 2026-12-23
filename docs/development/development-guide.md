# Development guide

| Field | Value |
| --- | --- |
| Document | Development guide |
| Version | 1.1 |
| Status | Approved |
| Owner | ingest-merge contributors |
| Last updated | 2026-12-23 |

## 1. Purpose

This guide says how to set up, run, test and release the service. It builds on nothing else.

## 2. Set-up

Use the development container (VS Code, "Reopen in Container"), or install uv and Docker and run
`docker compose up -d db`, `uv sync` and `uv run pre-commit install`. The Python version is pinned
to 3.12 in `.python-version`.

## 3. Everyday commands

| Command | What it does |
| --- | --- |
| `make dev` | Starts the database and runs the API with reload |
| `make fmt` | Formats and applies safe lint fixes |
| `make check` | Lock check, lint, strict types, layering, security scan |
| `make lock-check` | Fails when `uv.lock` does not match `pyproject.toml` |
| `make audit` | Known vulnerabilities in locked dependencies |
| `make migrate` | Applies pending Alembic revisions to the database in `INGEST_DATABASE_URL` |
| `make migration m="..."` | Generates a revision from the models |
| `make test` | Unit tests |
| `make test-int` | Integration tests against the compose database |
| `make test-e2e` | Starts the server and calls it over HTTP |
| `make test-all` | Every level with a 95 percent line and branch coverage gate |
| `make test-lowest` | The suite with every runtime dependency at its lowest allowed version |
| `make build` | Wheel and sdist |
| `make image` | Container image |
| `make docs` | Builds this site in strict mode |
| `make diagrams` | Renders every PlantUML source to SVG |

## 4. Repository layout

| Path | Holds |
| --- | --- |
| `src/ingest_merge/domain` | Domain logic, no framework imports |
| `src/ingest_merge/db` | SQLAlchemy models, engine, repositories, Alembic revisions |
| `src/ingest_merge/routers`, `schemas`, `templates` | The HTTP layer, as in the FastAPI guide to bigger applications |
| `src/ingest_merge/main.py`, `dependencies.py`, `security.py`, `config.py` | App factory, providers, authentication, settings |
| `tests/unit`, `tests/integration`, `tests/e2e` | Tests by level; the directory sets the marker |
| `docs/` | Engineering and user documents |
| `docs/diagrams/` | PlantUML sources with their rendered SVG |

## 5. Continuous integration

| Job | Runs |
| --- | --- |
| `static` | Lock check, lint, types, layering, security scan, dependency audit, markdownlint |
| `test` | `make test-all` on Python 3.12 and 3.13 with a PostgreSQL service |
| `lowest` | `make test-lowest` on Python 3.12 with a PostgreSQL service |
| `package` | Wheel build, install into a clean environment, image build |
| `docs` | Strict site build and diagram comparison |
| CodeQL, dependency review | Code scanning and pull request dependency checks |

## 6. Dependencies

The exact versions are in `uv.lock`, which is committed. Installs in CI, in the image and on
Read the Docs use `uv sync --locked`, which fails when the lock is out of date.

A lower bound in `pyproject.toml` is a version the suite passes against, and `make test-lowest`
proves it. Raise a bound when the code starts to need a newer release. An upper bound is added
only with a comment that gives its reason. The container image is pinned by digest, uv by
version, and every GitHub Action by commit. Dependabot proposes updates to each of them weekly.

## 7. Database revisions

Change the models in `src/ingest_merge/db/models.py`, then run
`make migration m="Describe the change"` to have Alembic propose a revision. Review it and keep
its `downgrade`. The service applies pending revisions at start-up. The migration tests run every
revision up and down and compare the models with the migrated schema.

## 8. Releases

A "Prepare X.Y.Z" change sets the version in `pyproject.toml` and `ingest_merge/__init__.py` and
dates the changelog section. Versions follow semantic versioning; a release that breaks
compatibility goes out as a release candidate first.

## 9. Commit rules

Short imperative subject, ASCII only, one change per pull request. The quality gate passes
before every commit.
