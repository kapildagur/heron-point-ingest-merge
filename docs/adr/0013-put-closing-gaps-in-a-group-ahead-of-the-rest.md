# ADR-0013: Put closing gaps in a group ahead of the rest

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

Leadership wants a "today's 20" per care manager in which members with a gap closing in under 30
days come first. The stakeholder confirmed the strength of the rule: any member with an open
gap closing within 30 days goes ahead of everyone else, and inside each group the existing
priority order applies unchanged. A Low-risk member with a closing gap therefore outranks a Very
High risk member without one. An outreach agent will read the view, so its contract must stay
stable, and the existing endpoints must keep working.

## Options considered

1. Add points for each urgent gap to the score. A large weight approximates the rule but lets a
   high risk member overtake a closing one, and the weight would need tuning.
2. Order by two keys: whether the member has an urgent gap, then the existing score. This is
   the stated rule and needs no weight.
3. Change the existing worklist. Every consumer of the worklist would see a new order unasked.

## Decision

Use option 2 in a new view. The sort key is "has an urgent gap" first, then the worklist score,
then the record id. An urgent gap is an open gap whose deadline is 0 to 29 days after the as-of
date. A deadline already past does not put a member in the first group, which is an assumption
because the stakeholder has no ruling; the entry carries `deadline_passed` in its notes so the
case stays visible. Each entry names its group in `bucket`. The response states the as-of date and the
ranking version `deadline-bucket-v1`. Setting `INGEST_RANK_DEADLINE_FIRST` to false gives
today's 20 the order of the worklist, which is the way back without a deployment.

## Consequences

The first group can hold more than 20 members, and then clinical risk orders them but the rest
of the care manager's list is not shown. A deadline cannot bring back a member who may not be
contacted, because those records are never selected. This replaces ADR-0012.

## Related requirements

ING-11, API-11, API-12, API-13.
