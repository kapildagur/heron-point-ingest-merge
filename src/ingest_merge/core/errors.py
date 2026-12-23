"""The exception hierarchy shared by every layer."""

from __future__ import annotations

__all__ = ["ConfigurationError", "DatabaseUnavailableError", "IngestMergeError"]


class IngestMergeError(Exception):
    """Base class of every error this service raises on purpose."""


class ConfigurationError(IngestMergeError):
    """A setting is missing or has an invalid value."""


class DatabaseUnavailableError(IngestMergeError):
    """The database cannot be reached or did not answer in time."""
