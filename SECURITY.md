# Security policy

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Report it privately through the repository's "Report a vulnerability" form under the Security
tab. Do not open a public issue. Expect an acknowledgement within 3 working days.

## Design notes that matter for security

- Configuration is read once at start-up. The database URL and the tenant tokens are secret
  values and are never logged or shown in `repr`.
- A bearer token identifies exactly one tenant, and every query is limited to that tenant.
- A request body above the configured size is refused before it is read in full.
- Error responses are problem documents that never echo the request input.
- Request input is untrusted. It is validated and bounded before use.
- Logs never contain request bodies or member-identifying data.
- The container runs as a non-root user.
- Test data is synthetic. Never commit real patient, customer or employer data.
