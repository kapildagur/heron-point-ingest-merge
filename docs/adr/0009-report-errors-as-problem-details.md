# ADR-0009: Report errors as problem details

| Field | Value |
| --- | --- |
| Status | Accepted |
| Date | 2026-12-23 |

## Context

Callers are programs. They need one error shape that says what went wrong and can be quoted in
a support request. Member data must not appear in an error body.

## Options considered

1. The default FastAPI bodies, which differ between validation errors and other errors.
2. RFC 9457 problem details for every error, mapped from domain exceptions in one place, with
   a request id.

## Decision

Use option 2. Handlers turn `InvalidPageError`, `MemberNotFoundError`, validation errors and
HTTP errors into `application/problem+json` with `type`, `title`, `status` and `detail`.
Validation errors list the location and message of each problem and never echo the input. Every
response carries an `X-Request-ID` header, and the same id is on each log line of the request. An
incoming id is accepted only if it matches a safe pattern.

## Consequences

Routes raise domain errors and never build error responses. The access log is written by the
service, so the server's own access log, which prints paths, is switched off.

## Related requirements

API-08, OPS-05, NFR-02.
