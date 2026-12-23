# ADR-0012: Weight deadlines in a new versioned view

| Field | Value |
| --- | --- |
| Status | Superseded by ADR-0013 |
| Date | 2026-12-23 |

## Context

Leadership wants a "today's 20" list per care manager in which gaps that close within 30 days
count for more. An outreach agent will read it, so its contract has to stay stable. The
existing worklist, lookup and search must keep working and keep their order.

## Options considered

1. Change the existing worklist to include the deadline weight. One list, but every consumer
   of the worklist sees a different order without asking for it.
2. Add a new view with its own response shape, ranked by the existing score plus a deadline
   term, and leave the worklist alone.
3. Multiply the score when a gap is urgent. A multiplier lets a deadline override clinical risk.

## Decision

Use option 2, with an additive term. Each urgent gap, meaning an open gap whose deadline is 0
to 29 days after the as-of date, adds the deadline weight to the score. The weight and the
window are settings, and a weight of 0 returns the order of the worklist, which is the way
back without a deployment. The response names its as-of date and carries a ranking version,
`deadline-weighted-v1`, so a consumer can detect a change of rule. An `as_of` parameter makes
the list reproducible.

## Consequences

Two lists now exist with different rules. A deadline moves a member up by a fixed amount and
cannot hide a high risk member. A new `gap_deadline` table holds the dates, keyed by source
member, and the earliest date among merged members is used.

## Related requirements

ING-11, API-11, API-12, API-13.
