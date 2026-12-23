# ADR-0008: The tenant comes from the credential

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

Every record belongs to one tenant. A tenant id sent in a URL or a header can be changed by the
caller and would make isolation depend on the caller's honesty.

## Options considered

1. A tenant id in the path or a header, checked against the token.
2. The token alone identifies the tenant.

## Decision

Use option 2. Settings hold a map from tenant id to token. A request carries `Authorization:
Bearer <token>`, and the service finds the tenant by comparing against every token in constant
time. The status page uses HTTP basic credentials, with the tenant id as user name, because a
browser cannot send a bearer header.

## Consequences

Tokens are long random values set in the environment. Rotating one needs a restart. A real
deployment would move to an identity provider and signed tokens. That change is confined to the
authentication module.

## Related requirements

API-05, API-07, A-03, OI-05.
