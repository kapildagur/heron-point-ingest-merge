# ADR-0006: Ingest a page once by its keys

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

Sources resend the same records and sometimes whole pages after a retry. A replay must create
no duplicate and change no golden record.

## Options considered

1. Track processed pages by content hash only.
2. Upsert each row on tenant, source and `member_key`, guarded by the snapshot date, and record
   the page hash on the run.

## Decision

Use option 2. A row write is applied only when its snapshot date is not older than the stored
one. The page hash on the ingest run lets the admin view show a replay.

## Consequences

A corrected page with the same snapshot date overwrites the earlier values. That follows the
rule that a re-export overwrites only if its time is not older.

## Related requirements

ING-02, ING-07, NFR-03.
