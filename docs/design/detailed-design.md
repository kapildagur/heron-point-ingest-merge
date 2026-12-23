# Detailed design

| Field | Value |
| --- | --- |
| Document | Detailed design |
| Version | 1.5 |
| Status | Approved |
| Owner | ingest-merge contributors |
| Last updated | 2026-12-23 |

## 1. Purpose

This document gives the package layout, the layering rules, and each class with its fields,
behaviour and errors, under the names used in the code. It builds on the software architecture
and the domain model.

## 2. Package layout

The layout follows the FastAPI guide to bigger applications. The domain is kept apart
so it can be read and tested without the framework.

| Path under `src/ingest_merge` | Holds |
| --- | --- |
| `main.py` | `create_app`: builds the settings, the logging, the engine lifespan, the routers, the exception handlers and the middleware |
| `config.py` | `Settings` and `load_settings` |
| `reference_data.py` | `load_nicknames`: reads the nickname file and builds the `NicknameDirectory` |
| `data/nicknames.csv` | The packaged nickname list, one formal name per row followed by its nicknames |
| `dependencies.py` | The `Depends` providers and their `Annotated` aliases |
| `security.py` | Bearer and basic authentication that map a credential to a tenant |
| `exception_handlers.py` | Maps domain and framework errors to problem documents |
| `responses.py` | `problem`, the one builder of problem responses |
| `middleware.py` | `AccessLogMiddleware` and `BodySizeLimitMiddleware` |
| `logging_config.py` | `configure_logging`: JSON logs through `dictConfig` |
| `routers/` | `health`, `ingest`, `members` and `admin`, one `APIRouter` each |
| `schemas/` | Pydantic request and response models, one module per area, and `examples.py` with the example bodies |
| `openapi.py` | `install_openapi_tidy`: keeps only the problem media type on error responses |
| `templates/` | `status.html`, rendered by Jinja2 |
| `domain/` | The framework-free code, including `deadlines` and `deadline_service` for gap deadlines: `models`, `normalise`, `matching`, `merge`, `ranking`, `page`, `nicknames`, `ports`, `ingest_service`, `member_service`, `errors` |
| `db/` | `models` (SQLAlchemy), `engine`, `repositories`, `migrate`, and `migrations/` (Alembic environment and revisions) |

![Package dependencies](../diagrams/package-dependencies.svg)

## 3. Layering rules

Import-linter checks three contracts in CI:

1. Layers, highest first: `main`, `routers`, `security`, `dependencies`, then
   `exception_handlers` and `middleware`, then `schemas` and `responses`, then `db` and
   `logging_config`, then `config` and `reference_data`, then `domain`. A module imports only
   from lower layers.
2. `domain` imports none of `fastapi`, `starlette`, `uvicorn`, `pydantic_settings`,
   `sqlalchemy`, `psycopg`, `alembic` and `jinja2`.
3. `db` imports none of `fastapi`, `starlette`, `uvicorn` and `jinja2`.

## 4. Classes

![Design classes](../diagrams/class-design.svg)

### 4.1 IngestService

| Member | Detail |
| --- | --- |
| Constructor | `unit_of_work: UnitOfWork`, `names: NicknameDirectory` |
| `ingest_page(tenant, page)` | Returns a `RunSummary`. Parses each row, then in one unit of work: locks the tenant, upserts each valid row, links each changed row, rebuilds each touched golden record, and records the run |
| Errors | Storage errors propagate and roll the transaction back |

### 4.2 MemberService

| Member | Detail |
| --- | --- |
| Constructor | `reader: MemberReader`, `weights: RankingWeights`, `clock: Callable[[], datetime]` |
| `lookup(tenant, member_key)` | Returns a `GoldenView`, or raises `MemberNotFoundError` |
| `search(tenant, care_manager, limit, offset)` | One page of records in id order |
| `worklist(tenant, care_manager, limit)` | Contactable records scored with the weights, highest first, ties by id |
| `status(tenant)` | A `StatusReport` |

### 4.3 Value objects of the domain

| Class | Fields | Rule |
| --- | --- | --- |
| `SourceMember` | Key, names, birth year, phone, care manager, risk level, gaps, last contact, opt-out, deceased flag and date, snapshot date, flags | Built only by `parse_member` |
| `GoldenFields` | The merged fields, `do_not_contact`, `consent_unknown`, `conflicts`, `member_count` | Built only by `build_golden` |
| `RankingWeights` | Seven numbers with the defaults in the table below | Set from configuration |
| `Page` | `snapshot_date`, `page`, `rows`, `content_hash` | Built only by `parse_page`, at most 500 rows |

| Weight | Default | Effect |
| --- | --- | --- |
| `risk` | 10 | Points per risk step, Low is 1 and Very High is 4 |
| `gap` | 5 | Points per open gap |
| `never_contacted_bonus` | 3 | Added when there is no contact |
| `recent_contact_days` and `recent_contact_penalty` | 7 and 8 | Subtracted for a contact inside the window |
| `consent_unknown_penalty` | 6 | Subtracted when consent is unknown |
| `unusable_phone_penalty` | 15 | Subtracted for no phone or a wrong number |

### 4.4 NicknameDirectory

| Member | Detail |
| --- | --- |
| `NicknameDirectory.from_rows(rows)` | Each row is a formal name followed by at least one nickname or variant spelling. Raises `ReferenceDataError` naming the row when a row has no nickname, has a blank cell, or repeats a formal name |
| `equivalent(first, second)` | True when the names are equal, or when both belong to one formal name. Case and surrounding space are ignored. A blank name is never equivalent |
| `__len__` | The number of formal names |

The directory is built once at start-up by `load_nicknames`, which reads the packaged file or the
file named by `INGEST_NICKNAME_FILE`. Lines that are blank or start with `#` are skipped. An
unreadable file, or an invalid row, stops the start and names the file and the row.

### 4.5 Gap deadlines and today's 20

`DeadlineService.load(tenant, text)` reads the CSV with `parse_gap_deadlines`, stores the rows by
upsert under the tenant lock, and returns the counts and the rejected rows. A row is refused for
an unusable key, measure or date. A year-first date with slashes is read. Any other format is
refused, because `01/12/2027` could mean two days.

`MemberService.todays_20(tenant, care_manager, as_of, limit)` selects the contactable records,
finds each one's earliest deadline per measure among its merged members, and splits the open
gaps with `split_gaps` into urgent (0 to 29 days after the as-of date) and overdue. The sort key
is: has an urgent gap first, then the worklist score, then the record id. The `score` in the
response is the worklist score and leaves out the deadline. Each entry names its `bucket`,
`closing_soon` or `standard`. An overdue gap does not put a member in the first group. It adds
`deadline_passed` to the notes, because the stakeholder has no ruling on past dates.

The response carries the as-of date and the version `deadline-bucket-v1`, which changes whenever
the rule changes. Rollback needs no deployment: set `INGEST_RANK_DEADLINE_FIRST` to false and
today's 20 takes the order of the worklist. The worklist, lookup and search are not touched.

### 4.6 Adapters

| Class | Detail |
| --- | --- |
| `SqlAlchemyUnitOfWork` | Called with no arguments, it opens an `AsyncSession` with a transaction, yields a `SqlAlchemyIngestStore`, and commits or rolls back on exit |
| `SqlAlchemyIngestStore` | Implements `IngestStore` with statements built from the table objects, on one session. The upsert is `insert().on_conflict_do_update()` guarded by the snapshot date and a row comparison with `IS DISTINCT FROM` |
| `SqlAlchemyMemberReader` | Implements `MemberReader` with read-only statements, each on its own session. Source keys are gathered with `array_agg` ordered by key |

The repositories select table columns and convert rows to the frozen dataclasses of the domain.
The ORM identity map and lazy loading are not used.

## 5. HTTP interface

| Method and path | Auth | Request | Success | Errors |
| --- | --- | --- | --- | --- |
| `POST /v1/ingest/pages` | Bearer | An export page | `200` run counts | `401`, `413`, `422` |
| `POST /v1/ingest/gap-deadlines` | Bearer | A CSV: `member_key`, `measure`, `close_by` | `200` counts of the load | `401`, `413`, `422` |
| `GET /v1/care-managers/{name}/todays-20` | Bearer | `as_of`, `limit` up to 20 | `200` the day, the ranking version `deadline-bucket-v1` and at most 20 entries | `401`, `422` |
| `POST /v1/members/lookup` | Bearer | `{"member_key": "..."}` | `200` golden record | `401`, `404`, `422` |
| `GET /v1/members` | Bearer | `care_manager`, `limit`, `offset` | `200` page of records | `401`, `422` |
| `GET /v1/care-managers/{name}/worklist` | Bearer | `limit` | `200` ranked entries | `401`, `422` |
| `GET /v1/admin/status` | Bearer | None | `200` status report | `401` |
| `GET /admin/status` | Basic | None | `200` HTML page | `401` |
| `GET /health/live`, `GET /health/ready` | None | None | `200` or `503` | None |

### 5.1 Contract

Every operation documents its request, its success response and each error it can return. Each
body has a typed model, each field has a description, and each model has an example.

The export row, `MemberRowIn`, documents the type each field should have but accepts any value.
A bad value in one row must not refuse the page: the row is kept, the value is cleared and the
row is flagged. A row without a usable key is rejected and recorded. Only a page that is not
an object, has no snapshot date or has more than 500 rows is refused with `422`.

The examples are rows of the shared synthetic sample. The ingest operation offers named
examples for a clean member, two records for one person, a deceased member, bad data, and a
page without a snapshot date. The lookup operation offers a merged person, a single record, an
unknown key and a malformed key. A reviewer can run each in Swagger and meet each of the
responses.

### 5.2 Errors

Every error is `application/problem+json`. A domain error maps to a status in one module:

| Error | Status | Title |
| --- | --- | --- |
| `InvalidPageError` | 422 | Invalid page |
| `MemberNotFoundError` | 404 | Member not found |
| `DatabaseUnavailableError` | 503 | Database unavailable |
| Request validation | 422 | Invalid request, with the location and message of each problem |
| Body above the limit | 413 | Content Too Large |
| Any other exception | 500 | Internal error, with no detail |

The body limit is applied by `BodySizeLimitMiddleware` before the body is read: a declared
`Content-Length` above the limit is refused at once, and a streamed body is counted as it
arrives.

## 6. Dependency providers

The routers receive services through `Depends`, so tests can replace any of them with
`app.dependency_overrides`.

| Provider | Returns |
| --- | --- |
| `get_settings` | The `Settings` held by the app |
| `get_engine` | The `AsyncEngine` created at start-up |
| `get_session_factory` | The `async_sessionmaker` that opens one session per unit of work |
| `get_ingest_service` | An `IngestService` over a `SqlAlchemyUnitOfWork` |
| `get_member_service` | A `MemberService` over a `SqlAlchemyMemberReader` and the configured weights |
| `current_tenant`, `admin_tenant` | The tenant of the bearer or basic credential |

## 7. Cross-cutting components

| Component | Library | Detail |
| --- | --- | --- |
| Request id | `asgi-correlation-id` | Reads `X-Request-ID` only when it matches `[A-Za-z0-9._-]{8,64}`, else generates a 32 character id, and returns it in the response |
| Logging | `python-json-logger` | `dictConfig` with one handler on stdout, a filter that adds the request id, and renamed fields `time`, `level`, `logger`, `request_id` |
| Status page | Jinja2 through `Jinja2Templates` | `templates/status.html`, with autoescaping, a language, a viewport and a dark-mode style |
| Settings | `pydantic-settings` | One frozen `Settings`, validated when the app is built |

## 8. Data model

![Database model](../diagrams/er-database.svg)

The models in `db/models.py` are the one description of the schema. Alembic compares them with
the database, and a test fails on any difference.

| Table | Key | Notable indexes |
| --- | --- | --- |
| `source_member` | tenant, `member_key` | tenant, `last_name_key` and birth year; `golden_id` |
| `golden_record` | `id` | tenant and care manager, for records that may be contacted |
| `ingest_run` | `id` | tenant and id; tenant and content hash |
| `row_flag` | run, member key, flag | None |
| `rejected_row` | run and row index | None |
| `review_candidate` | tenant and both keys | None |
| `gap_deadline` | tenant, `member_key` and measure | None |

`row_flag` keeps the flags raised in each run. The status page counts flags from the stored
members, so a replayed page does not count its flags twice.

`source_member.last_name_key` is a computed column holding `lower(last_name)`, so matching
compares names the same way everywhere.

## 9. Configuration

| Variable | Default | Rule |
| --- | --- | --- |
| `INGEST_DATABASE_URL` | None | Required, kept secret |
| `INGEST_TENANT_TOKENS` | None | Required JSON object of tenant id to token, tokens of at least 16 characters |
| `INGEST_LOG_LEVEL` | `INFO` | One of DEBUG, INFO, WARNING, ERROR |
| `INGEST_DB_POOL_MIN_SIZE`, `INGEST_DB_POOL_MAX_SIZE` | 1 and 10 | 1 to 100, minimum not above maximum; they set the pool size and its overflow |
| `INGEST_DB_CONNECT_TIMEOUT_SECONDS` | 10 | Above 0, at most 120 |
| `INGEST_MAX_BODY_BYTES` | 2000000 | 1024 to 50000000 |
| `INGEST_RANK_DEADLINE_FIRST` | true | Put members with an urgent gap first; false returns the worklist order |
| `INGEST_RANK_DEADLINE_WINDOW_DAYS` | 30 | A gap is urgent when its deadline is fewer days away than this |
| `INGEST_NICKNAME_FILE` | The packaged list | Path of a UTF-8 CSV file with the same layout; read once at start-up |
| `INGEST_RANK_*` | See section 4.3 | Non-negative numbers |
