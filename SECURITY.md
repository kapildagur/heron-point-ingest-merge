# Security policy

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Report it privately through the repository's "Report a vulnerability" form under the Security
tab. Do not open a public issue. Expect an acknowledgement within 3 working days.

## Design notes that matter for security

- Configuration is read once at start-up. The database URL is a secret value and is never
  logged or shown in `repr`.
- Request input is untrusted. It is validated and bounded before use.
- Logs never contain request bodies or member-identifying data.
- The container runs as a non-root user.
- Test data is synthetic. Never commit real patient, customer or employer data.
