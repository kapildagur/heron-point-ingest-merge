# Contributing

## Set up

Open the folder in the development container, or install [uv](https://docs.astral.sh/uv/)
and Docker, then run:

```bash
docker compose up -d db
uv sync
uv run pre-commit install
```

## Before you open a pull request

1. Run `make check` and `make test-all`. Both must pass.
2. Add or change tests for the behaviour you touch. Put each test at the lowest level that can
   prove it: `tests/unit`, `tests/integration` or `tests/e2e`.
3. Update the documents, the user documentation and `CHANGELOG.md` in the same change.
4. Keep one change per pull request, and say in its description what changes and why.

## Commit messages

Write a short subject in the imperative ("Reject an empty export"), using ASCII only. Add a body
of a few lines only when the reason is not obvious from the subject.

## Layering

The web modules (`main`, `routers`, `security`, `dependencies` and the rest) may import `db`,
`config` and `domain`. `db` may import `config` and `domain`. `domain` imports no framework, ORM
or driver. `make arch` enforces this.
