# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- A FastAPI service with `GET /health/live` and `GET /health/ready`.
- A PostgreSQL connection pool that is opened at start-up. The service refuses to start
  when the database cannot be reached.
- Settings read from `INGEST_*` environment variables and validated at start-up.
