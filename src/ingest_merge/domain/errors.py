"""The exception hierarchy shared by every layer."""

from __future__ import annotations

__all__ = [
    "ConfigurationError",
    "DatabaseUnavailableError",
    "IngestMergeError",
    "InvalidDeadlineFileError",
    "InvalidPageError",
    "MemberNotFoundError",
    "ReferenceDataError",
]


class IngestMergeError(Exception):
    """Base class of every error this service raises on purpose."""


class ConfigurationError(IngestMergeError):
    """A setting is missing or has an invalid value."""


class DatabaseUnavailableError(IngestMergeError):
    """The database cannot be reached or did not answer in time."""


class InvalidPageError(IngestMergeError):
    """An export page is not a usable document."""


class MemberNotFoundError(IngestMergeError):
    """No member with the given key exists for the tenant."""


class ReferenceDataError(IngestMergeError):
    """A reference data file cannot be read or holds an invalid row."""


class InvalidDeadlineFileError(IngestMergeError):
    """A gap deadlines file is not a usable CSV."""
