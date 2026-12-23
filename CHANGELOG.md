# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- A FastAPI service with `GET /health/live` and `GET /health/ready`.
- A PostgreSQL connection pool that is opened at start-up. The service refuses to start
  when the database cannot be reached.
- Settings read from `INGEST_*` environment variables and validated at start-up.
- `POST /v1/ingest/pages` stores one export page. Sending the same page again changes no row and
  no count, and an older snapshot never overwrites a newer one.
- Member normalisation: four opt-out codings become yes, three become no, a blank is unknown, and
  an unusable phone number is cleared and flagged. A row without a usable `member_key` is
  rejected and recorded.
- Automatic merge of nickname variants that share last name, birth year and phone. The nickname
  directory is a data file, `nicknames.csv`, with one formal name per row. Point
  `INGEST_NICKNAME_FILE` at your own list. A bad row stops the start and names the row. Near matches
  are listed for review and never merged. Open gaps are the union of the merged members.
- Do-not-contact for any member who opted out or is deceased, which no later snapshot or merge
  clears.
- `POST /v1/members/lookup`, `GET /v1/members` and
  `GET /v1/care-managers/{care_manager}/worklist`, limited to the tenant of the bearer token.
- `GET /admin/status` and `GET /v1/admin/status` for runs, counts, flags and rejected rows.
- Errors as RFC 9457 problem documents, and an `X-Request-ID` on every response and log line.
- Database schema managed with Alembic. `make migrate` applies pending revisions, and the
  service applies them at start-up.
- The status page is a Jinja2 template with autoescaping. Logs are JSON through
  `python-json-logger`, and request ids come from `asgi-correlation-id`.
- A request body above `INGEST_MAX_BODY_BYTES` (default 2000000) is refused with `413` before it
  is read in full.
- Dependencies are locked in `uv.lock` and installed with `--locked`. Every lower bound is tested
  by `make test-lowest`, and the container image and GitHub Actions are pinned.
- The API documents every request, success response and error response with a typed schema,
  field descriptions and examples from the shared sample. The named examples include the error
  cases, so each can be run from Swagger.
- `GET /v1/care-managers/{care_manager}/todays-20` ranks a care manager's contactable members with
  those who have an open gap closing in under 30 days first, and the worklist order inside each
  group. Its response names
  the as-of date and the ranking version. `POST /v1/ingest/gap-deadlines` loads the close-by dates
  from a CSV, idempotently. The existing endpoints are unchanged.
- Design documents: research, use cases, domain model, architecture, decisions, detailed design
  and a test plan.
