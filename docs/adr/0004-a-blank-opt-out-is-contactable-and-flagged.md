# ADR-0004: A blank opt-out is contactable and flagged

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

22 of 115 sample members have a blank `outreach_opt_out`. Opting out is an explicit act, so a
blank is the absence of a recorded choice. Treating it as do-not-contact would remove about one
member in five from every list and hurt the goal of closing gaps before the measure year ends.

## Options considered

1. Treat blank as do-not-contact until confirmed.
2. Treat blank as contactable, mark it `consent_unknown`, and rank it below a recorded no.

## Decision

Use option 2. The flag is returned in every record and shown in the admin view so Compliance
can review the population.

## Consequences

An agent may contact a member whose preference was never captured. Compliance owns the review
of that population.

## Related requirements

CNS-04, ING-05.
