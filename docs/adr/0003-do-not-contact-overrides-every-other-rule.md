# ADR-0003: Do-not-contact overrides every other rule

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

Contacting an opted-out or deceased member is a compliance incident. Sources disagree, arrive
late and carry mixed codings for the opt-out flag. Three deceased members in the sample export
still have open gaps and one of them has opt-out `no`.

## Options considered

1. Apply the newest-wins rule to the suppression fields like any other field.
2. Let any source that says opted out or deceased set do-not-contact, whatever its date.

## Decision

Use option 2. Only an explicit operator action may clear the flag, which is an open issue
(OI-03). A merge never clears it.

## Consequences

A stale record can suppress a member who has since opted back in. That error costs one missed
contact and is preferred to a contact that must not happen.

## Related requirements

CNS-01, CNS-02, CNS-03.
