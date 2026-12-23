# ingest-merge

A FastAPI service that ingests member exports into PostgreSQL, merges them into one record per
member and serves that record over an API.

## Status

Pre-release. The service skeleton, health endpoints and quality gates are in place. The ingest
and merge behaviour is not built yet.

## Quick start

You need Docker and [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env
docker compose up -d db
uv sync
make dev
curl http://127.0.0.1:8000/health/ready
```

To run everything in containers, use `docker compose up --build`. To work in a development
container, open the folder in VS Code and choose "Reopen in Container".

## Everyday commands

| Command | What it does |
| --- | --- |
| `make fmt` | Format and apply safe lint fixes |
| `make check` | Lint, strict types, layering, security scan |
| `make test` | Unit tests |
| `make test-int` | Integration tests, which need the database |
| `make test-e2e` | Starts the server and calls it over HTTP |
| `make test-all` | All levels with the 95 percent coverage gate |
| `make audit` | Known vulnerabilities in locked dependencies |
| `make build` | Wheel and sdist |

## Layout

`core` holds domain logic and imports no framework. `infra` holds the database and logging.
`api` holds the HTTP layer. Import-linter enforces the order `api`, `infra`, `core`.

## Contributing and license

Run `make check` and `make test-all` before opening a pull request. Released under the MIT
license.
