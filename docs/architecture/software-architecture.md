# Software architecture

| Field | Value |
| --- | --- |
| Document | Software architecture |
| Version | 1.1 |
| Status | Approved |
| Owner | ingest-merge contributors |
| Last updated | 2026-12-23 |

## 1. Purpose

This document describes how ingest-merge is built to meet its requirements: the building blocks,
how they behave at run time, where they are deployed, and which decisions cut across them. It
builds on the requirements specification, the use case model, the domain model and the research.
The decisions it relies on are in the decision records.

## 2. Drivers

| Driver | Source | Effect on the design |
| --- | --- | --- |
| A replayed page changes nothing | ING-02, NFR-03 | Upsert on natural key guarded by snapshot date, one ingest per tenant at a time |
| A false merge is worse than a miss | MRG-01 to MRG-03 | Deterministic strict rule and a review list |
| No contact with opted-out or deceased members | CNS-01 to CNS-03 | Suppression is computed in the domain and filtered in the query |
| Lookup under 200 ms at the 95th percentile | NFR-01 | Indexed lookup by key, merged fields stored, no merge at read time |
| Member data never in logs or URLs | NFR-02, C-03 | Identifiers in request bodies, log lines carry counts only |
| Many tenants in one deployment | API-05, A-03 | Tenant comes from the credential and is part of every key and query |
| Cheap near real-time freshness | Stakeholder | Scheduled incremental pull, no streaming cluster |

## 3. System context

![System context](../diagrams/component-context.svg)

Source systems send export pages. Agents and care managers read records. Data stewards watch
ingest. The only stateful dependency is PostgreSQL.

## 4. Building blocks

![Building blocks](../diagrams/component-system.svg)

| Block | Responsibility | Depends on |
| --- | --- | --- |
| Web layer: `main`, `routers`, `dependencies`, `security`, `schemas`, `exception_handlers`, `middleware`, `templates` | HTTP routing, authentication, request and response models, the status page, error mapping, request ids, size limit | `domain`, `db`, `config` |
| `domain` | Normalise, match, merge and rank. The two use-case services. The storage ports. The nickname directory | Nothing outside the standard library |
| `db` | SQLAlchemy models, the async engine and its pool, the repositories that implement the ports, the Alembic revisions | `domain`, `config` |
| `config`, `logging_config`, `reference_data` | Validated settings, JSON logging, the loader of the nickname data file | `domain` |

The domain is the part that changes when the rules change, and it imports no web framework, ORM,
database driver or settings library. Import-linter enforces the layer order and forbids those
imports in the domain (ADR-0007).

## 5. Runtime views

### 5.1 Ingest a page

![Ingest an export page](../diagrams/sequence-ingest-page.svg)

The whole page is one transaction. A failure rolls back every row, so a caller can send the page
again. Ingests of one tenant take a transaction-scoped advisory lock and run one at a time.
Ingests of different tenants run in parallel.

### 5.2 Link a member to a golden record

![Linking decision](../diagrams/activity-link-member.svg)

### 5.3 Get a worklist

![Get a worklist](../diagrams/sequence-worklist.svg)

Do-not-contact records are removed by the query, so no score decides about suppression.

## 6. Deployment

![Deployment on Render](../diagrams/deployment-render.svg)

The container image is built from the repository's Dockerfile. The service listens on the port
in `PORT` and applies pending database revisions at start-up before it serves traffic. If the
database is unreachable or a setting is invalid, it stops with an error that names the cause.

## 7. Cross-cutting concerns

| Concern | Approach |
| --- | --- |
| Authentication | A bearer token maps to one tenant, compared in constant time. The status page uses basic credentials of tenant id and token (ADR-0008) |
| Errors | Domain errors map to RFC 9457 problem details in one place, with a request id (ADR-0009) |
| Logging | `python-json-logger` through one `dictConfig`. Lines hold counts and the request id, never member data |
| Request ids | `asgi-correlation-id`, which accepts an incoming id only when it is short and plain |
| Request size | A middleware refuses a body above `INGEST_MAX_BODY_BYTES` before it is read |
| Status page | A Jinja2 template with autoescaping |
| Configuration | One settings object, validated when the app is built |
| Reference data | The nickname file is read and validated at start-up. An invalid row stops the start and names the row |
| Schema changes | Alembic revisions generated from the SQLAlchemy models, each reversible, applied at start-up under a lock (ADR-0011) |
| Idempotency | Natural key and snapshot date (ADR-0006) |
| Tenancy | A tenant column in every table, key and query |

## 8. How the quality requirements are met

| Requirement | How it is met |
| --- | --- |
| NFR-01 lookup latency | `source_member` primary key on tenant and key, a join to the stored golden record, merged fields precomputed at ingest |
| NFR-02 no member data in logs | The ingest endpoint and the access log write only counts, route templates and the request id; a test scans log output |
| NFR-03 concurrent ingest | Per-tenant advisory lock inside the page transaction |
| NFR-04 fail at start-up | Settings are validated in `create_app`; the pool must open and the migration must apply |
| NFR-06 scale to 5 million records | Section 9 |
| NFR-07 reversible revisions | Every revision has a `downgrade`; tests run them up and down and compare the models with the migrated schema |

## 9. Scaling to 5 million records per tenant

The source allows 25 records per page and 5 requests per second. A full pull is 200,000 pages,
about 11 hours, so the service never re-pulls everything. The design for production is:

* **Incremental pull.** A fetch worker keeps a high-water mark per feed and asks only for
  changes. If the source cannot filter by time, the worker pulls in page order and stops at the
  first page whose rows are all unchanged.
* **Queue between fetch and ingest.** The worker puts pages in a durable queue. A Postgres table
  read with `FOR UPDATE SKIP LOCKED` needs no new infrastructure. A broker replaces it when
  volume needs it.
* **Backpressure.** The queue has a depth limit. When it is full, the fetch worker waits, so the
  slow stage sets the pace and memory stays bounded.
* **Retries.** The fetch worker spaces calls with a token bucket at 5 per second, honours
  `Retry-After` on `429`, and retries with exponential backoff and jitter. After a set number of
  attempts the page goes to a dead-letter table with its reason.
* **Throughput of ingest.** Rows are written in batches with `unnest` instead of one statement
  per row. Tenants ingest in parallel, and one tenant ingests serially to keep merges correct.
* **Data layout.** `source_member` is partitioned by a hash of the tenant, and lookups stay on
  the primary key.

What PostgreSQL gives up: horizontal write scaling, so one tenant's ingest is bound by one
primary; sub-second propagation, so freshness is minutes; and hard isolation between tenants,
which share tables and are separated by a column.

## 10. Risks

| Risk | Effect | Mitigation |
| --- | --- | --- |
| The source has no update time per row (OI-01) | The wrong value may win a conflict | Conflicts are listed in the record and the status view |
| The nickname data is incomplete (OI-04) | Some duplicates are missed | The list is a data file its owner can extend, and near matches go to the review list |
| Blank consent is treated as contactable (ADR-0004) | A member without a recorded choice may be contacted | The flag is on every record; Compliance reviews the population |
| A free instance sleeps | The first request after idle takes about a minute | Documented in the README |
| One statement per row | Slow ingest for large pages | Pages are capped at 500 rows; batching is the planned change |
| Keys from different feeds can collide (OI-07) | Two people could share one stored row | Planned for 0.3: the source name joins the key |
