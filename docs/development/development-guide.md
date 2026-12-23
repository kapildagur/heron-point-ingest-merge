# Development guide

| Field | Value |
| --- | --- |
| Document | Development guide |
| Version | 0.1 |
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
| `make check` | Lint, strict types, layering, security scan |
| `make audit` | Known vulnerabilities in locked dependencies |
| `make test` | Unit tests |
| `make test-int` | Integration tests against the compose database |
| `make test-e2e` | Starts the server and calls it over HTTP |
| `make test-all` | Every level with a 95 percent line and branch coverage gate |
| `make build` | Wheel and sdist |
| `make image` | Container image |
| `make docs` | Builds this site in strict mode |
| `make diagrams` | Renders every PlantUML source to SVG |

## 4. Repository layout

| Path | Holds |
| --- | --- |
| `src/ingest_merge/core` | Domain logic, no framework imports |
| `src/ingest_merge/infra` | Database pool and logging |
| `src/ingest_merge/api` | HTTP layer |
| `tests/unit`, `tests/integration`, `tests/e2e` | Tests by level; the directory sets the marker |
| `docs/` | Engineering and user documents |
| `docs/diagrams/` | PlantUML sources with their rendered SVG |

## 5. Continuous integration

| Job | Runs |
| --- | --- |
| `static` | Lint, types, layering, security scan, dependency audit, markdownlint |
| `test` | `make test-all` on Python 3.12 and 3.13 with a PostgreSQL service |
| `package` | Wheel build, install into a clean environment, image build |
| `docs` | Strict site build and diagram comparison |
| CodeQL, dependency review | Code scanning and pull request dependency checks |

## 6. Releases

A "Prepare X.Y.Z" change sets the version in `pyproject.toml` and `ingest_merge/__init__.py` and
dates the changelog section. Versions follow semantic versioning; a release that breaks
compatibility goes out as a release candidate first.

## 7. Commit rules

Short imperative subject, ASCII only, one change per pull request. The quality gate passes
before every commit.
