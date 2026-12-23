# ADR-0007: Domain services depend on ports

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

The rules for matching, merging and suppression decide what the service does, and they change
more often than the web framework or the database. If the use cases call SQL directly they
cannot be tested without a database, and a change of store reaches into the rules.

## Options considered

1. Route handlers call SQL helpers directly. Short, and untestable without a database.
2. Use-case services in the core call storage through interfaces. The database adapter
   implements them, and the framework layer wires them together.

## Decision

Use option 2. `IngestService` and `MemberService` live in `domain` and depend on the protocols
`IngestStore`, `MemberReader` and `UnitOfWork`. Adapters in `db` implement them. FastAPI
`Depends` functions in the web layer build the services, which keeps the wiring in one place and lets
tests replace any part.

## Consequences

Use cases are unit-tested with an in-memory store. There is one more layer to read. Import-linter
enforces the direction so the layering cannot erode.

## Related requirements

NFR-04, NFR-05, DR-01 to DR-10.
