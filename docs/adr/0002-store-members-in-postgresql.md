# ADR-0002: Store members in PostgreSQL

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

The service needs idempotent upserts, an index on the source key, filters by care manager and
tenant, and a record of every ingest run. Production is about 5 million source records per
tenant. The agents want near real-time data without an always-on streaming cluster.

## Options considered

1. PostgreSQL with unique constraints and `INSERT ... ON CONFLICT`.
2. A document store. Simple writes, weak constraints for idempotency and tenant scoping.
3. A streaming platform with a materialised view. Fresh, but costs an always-on cluster.

## Decision

Use PostgreSQL. Idempotency comes from a unique key on tenant, source and `member_key`, and
from a content hash per page. Page ingest is queued in a later release to absorb bursts.

## Consequences

The store gives up horizontal write scaling and sub-second propagation. Freshness is the pull
interval plus ingest time, which is minutes. One database holds all tenants, separated by a
tenant column on every table and every query.

## Related requirements

ING-02, NFR-01, NFR-03, NFR-06.
