# ADR-0001: Look up a member with a POST body

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

Agents look up a member by source `member_key`. In production every field is PHI, and the
Data Integration Lead ruled that identifiers never appear in URLs or query strings, because
URLs reach proxy logs and browser history.

## Options considered

1. `GET /v1/members/{member_key}`. Familiar, cacheable, and puts the identifier in the URL.
2. `POST /v1/members/lookup` with the key in the body. Not cacheable by default, and keeps the
   identifier out of every URL.

## Decision

Use option 2. Care manager names are not member identifiers, so list and worklist endpoints
may carry them in the path or query.

## Consequences

Lookups are not cacheable at an intermediary. A p95 target of 200 ms is met by the database
index on the key, not by caching.

## Related requirements

API-01, C-03, NFR-02.
