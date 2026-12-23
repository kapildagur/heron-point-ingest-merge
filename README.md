# ingest-merge

A FastAPI service that ingests member export pages into PostgreSQL, merges duplicates into one
golden record per person, and serves those records to outreach agents and care managers.

Documentation: [docs/index.md](docs/index.md). Build the site with `make docs`.

## What it does

* Ingests one export page per request, idempotently. Sending a page again changes no row and no
  count, and an older snapshot never overwrites a newer one.
* Merges nickname variants that share last name, birth year and phone, using a nickname file you
  can replace with `INGEST_NICKNAME_FILE`. Near matches go to a
  review list and are never merged. A shared phone number alone never merges two people.
* Keeps do-not-contact absolute. Any source that says opted out, or deceased, suppresses the
  member, and no later snapshot or merge clears it.
* Serves lookup by source key, search by care manager, and a ranked worklist per care manager.
* Serves a "today's 20" per care manager that puts members with a gap closing in under 30
  days ahead of everyone else, and keeps the worklist order inside each group. Load the dates
  with `POST /v1/ingest/gap-deadlines` (a CSV of `member_key`, `measure`, `close_by`). Setting
  `INGEST_RANK_DEADLINE_FIRST=false` returns the worklist order without a deployment.
* Isolates tenants by credential: a bearer token identifies exactly one tenant.
* Reports ingest runs, counts, flags and rejected rows on a status page.

## Status

Version 0.1, pre-release. Claims ingest, the scheduled pull from the source API, the metrics
endpoint and acting on review candidates are planned for 0.3 (see the requirements).

## Quick start

You need Docker and [uv](https://docs.astral.sh/uv/).

```bash
docker compose up -d db
uv sync
make dev
```

In another terminal, ingest one page and read the record back. The token below is the local
development token from `.env.example`.

```bash
TOKEN=local-dev-token-0123456789
curl -s -X POST localhost:8000/v1/ingest/pages \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"snapshot_date": "2026-12-15", "page": 1, "data": [{
        "member_key": "SYN-M-000001", "first_name": "Mike", "last_name": "Prewitt",
        "birth_year": 1949, "phone": "(414) 555-0178", "care_manager": "Huang J.",
        "risk_level": "High", "open_gaps": ["CBP"], "outreach_opt_out": "no",
        "deceased_date": null}]}'
curl -s -X POST localhost:8000/v1/members/lookup \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"member_key": "SYN-M-000001"}'
curl -s "localhost:8000/v1/care-managers/Huang%20J./worklist" -H "Authorization: Bearer $TOKEN"
```

Open `http://localhost:8000/docs` for the interactive API. Press *Authorize* and enter the token,
then open an operation and pick one of its named examples, which are rows of the shared sample.
The examples include error cases, such as an unknown key, and every response is listed with an
example. The status page is at `http://localhost:8000/admin/status` (user `heron-point`, the
same token as the password).

To run everything in containers, use `docker compose up --build`. To work in a development
container, open the folder in VS Code and choose "Reopen in Container".

## Deployed service

A Render Blueprint, `render.yaml`, creates the web service and its PostgreSQL database. Set
`INGEST_TENANT_TOKENS` in the dashboard, for example `{"heron-point": "<a long random token>"}`.

The free web service sleeps after 15 minutes without traffic. If the first request is slow or
fails, wait about a minute and retry. A request to `/health/live` warms it up.

## Assumptions

* A page is a snapshot or a delta of the same panel, so replaying it is safe.
* A source never hard-deletes a member.
* The export has no update time per row, so the page snapshot date stands in for it. When two
  merged members disagree, the newer snapshot wins, then the more recent contact. Open gaps are
  the union. Fields still in conflict are listed on the record.
* A blank opt-out is not an opt-out. Such members stay contactable, are marked
  `consent_unknown`, and rank below members with a recorded no.
* Tenant tokens are long random values set in the environment.

## Data defects found in the sample export, and how they are handled

| Defect | Handling |
| --- | --- |
| Three pairs of nickname variants under different keys | Merged automatically when last name, birth year, phone and first name all agree |
| 25 phone numbers shared by unrelated people | A phone number alone never merges anyone |
| Opt-out coded as yes, Y, 1, TRUE, N, no, 0 or blank | Normalised to yes, no or unknown |
| Three deceased members who still have open gaps | Excluded from every worklist, whatever their opt-out says |
| Five unusable phone numbers | The member is kept, the number is cleared and the row is flagged |
| Twenty members whose last outcome is `wrong_number` | Ranked lower and marked on the worklist |
| Claims with codes that are not gap measures | Not used to close gaps |
| No per-record update time | See the assumptions |

## Cut list

Planned for 0.3: claims ingest, a list of flagged members on the status page (today it shows
flag totals by kind and every rejected row), the scheduled pull with rate limiting and retries, `/metrics`,
splitting a merge, and acting on review candidates. A benchmark for the lookup latency budget
is the next test to add. Ingest writes one statement per row and is capped at 500 rows per page.

## Scaling to 5 million records per tenant

The source returns 25 records per page at 5 requests per second, so a full pull is about 11
hours. The service therefore pulls incrementally: a fetch worker keeps a high-water mark per
feed, or stops at the first page whose rows are all unchanged. It puts pages in a durable queue,
which can be a Postgres table read with `FOR UPDATE SKIP LOCKED`, and ingest workers take from
it. The queue has a depth limit, so a slow ingest slows the fetcher instead of growing memory.
The fetcher spaces calls with a token bucket, honours `Retry-After` on `429`, and retries with
exponential backoff and jitter. After a set number of attempts a page goes to a dead-letter
table with its reason. Ingest writes rows in batches with `unnest`, runs tenants in parallel and
one tenant at a time, and `source_member` is partitioned by a hash of the tenant.

PostgreSQL gives up horizontal write scaling, so one tenant's ingest is bound by one primary;
sub-second freshness, so data is minutes old; and hard isolation between tenants, who share
tables and are separated by a column.

## Layout

The layout follows the FastAPI guide to bigger applications. `domain` is the framework-free
code. `db` holds the SQLAlchemy models, the repositories and the Alembic revisions. `routers`,
`schemas`, `templates`, `dependencies`, `security` and `main` are the web layer. Import-linter
enforces the layering.

## Everyday commands

| Command | What it does |
| --- | --- |
| `make fmt` | Format and apply safe lint fixes |
| `make check` | Lint, strict types, layering, security scan |
| `make test` | Unit tests |
| `make test-all` | All levels with the 95 percent coverage gate |
| `make migration m="..."` | Generate a revision from the models |
| `make migrate` | Apply pending revisions |
| `make docs` | Build the documentation in strict mode |

## Contributing and license

Run `make check` and `make test-all` before opening a pull request. See
[CONTRIBUTING.md](CONTRIBUTING.md). Released under the MIT license.
