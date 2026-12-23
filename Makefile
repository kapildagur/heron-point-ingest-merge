# Defaults to the database in compose.yaml; override in the environment (CI does).
export INGEST_DATABASE_URL ?= postgresql://ingest:ingest-local-only@localhost:5432/ingest

.DEFAULT_GOAL := check
.PHONY: dev fmt lint type arch security audit check test test-int test-e2e test-all build image docs diagrams clean

dev:            ## Start the database and run the API with reload
	docker compose up -d db
	uv run uvicorn ingest_merge.api.app:create_app --factory --reload

fmt:            ## Format and apply safe lint fixes
	uv run ruff format
	uv run ruff check --fix

lint:           ## Lint and check formatting
	uv run ruff check
	uv run ruff format --check

type:           ## Strict type check
	uv run mypy

arch:           ## Enforce layering and forbid import cycles
	uv run lint-imports

security:       ## Static security scan
	uv run bandit -q -c pyproject.toml -r src

audit:          ## Known vulnerabilities in locked dependencies
	uv export --frozen --no-dev --no-emit-project -o .tmp/requirements.txt
	uv run pip-audit -r .tmp/requirements.txt --disable-pip

check: lint type arch security   ## All static checks

test:           ## Unit tests with the coverage gate
	uv run pytest tests/unit --cov --cov-report=term-missing --cov-fail-under=0

test-int:       ## Integration tests (needs the database: docker compose up -d db)
	uv run pytest tests/integration

test-e2e:       ## End-to-end tests against a started server
	uv run pytest tests/e2e

test-all:       ## Every level, coverage gate at 95 percent
	uv run pytest --cov --cov-report=term-missing

build:          ## Build the wheel and sdist
	uv build

docs:           ## Build the site in strict mode
	uv run --group docs mkdocs build --strict

diagrams:       ## Render PlantUML sources to SVG
	./scripts/render-diagrams.sh

image:          ## Build the container image
	docker build -t ingest-merge:local .

clean:
	rm -rf dist build .mypy_cache .ruff_cache .pytest_cache .coverage* htmlcov .tmp/requirements.txt
