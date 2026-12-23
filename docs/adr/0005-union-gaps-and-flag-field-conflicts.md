# ADR-0005: Union gaps and flag field conflicts

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

The rule from the business is that the newest event time wins. Export rows carry no per-record
update time, only a page snapshot date. In the sample, two Brightman records differ in care
manager and in open gaps, with the same `last_contact_at`.

## Options considered

1. Take every field from the record with more populated fields.
2. Take the union of gaps. For other fields take the newer snapshot, then the more recent
   `last_contact_at`, and flag a field that still conflicts.

## Decision

Use option 2. A gap closed in only one source is not proven closed, so the union is the safe
reading. The flag makes conflicts visible instead of silently winning or losing a merge.

## Consequences

A member may stay on a list for a gap that was closed in one source. The flagged fields give a
data steward the cases to correct.

## Related requirements

MRG-04, MRG-05, OI-01, OI-02.
