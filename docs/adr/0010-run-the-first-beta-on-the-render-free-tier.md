# ADR-0010: Run the first beta on the Render free tier

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

The beta needs a public URL and a PostgreSQL database for a review window of a few days, at no
cost, deployed from a Dockerfile.

## Options considered

1. Render free web service and free database.
2. Fly.io, which needs a card on file.
3. Railway, which gives limited free credit.

## Decision

Use option 1. The repository holds a Blueprint, `render.yaml`, that creates both resources.

## Consequences

The web service sleeps after 15 minutes without traffic and takes about a minute to start. The
free database expires after 30 days. Neither suits production. The README says how to warm the
service. A production deployment would use paid instances.

## Related requirements

C-04, NFR-04.
