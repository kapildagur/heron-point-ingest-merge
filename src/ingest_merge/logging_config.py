"""Logging setup: one JSON line per record, each carrying the request id."""

from __future__ import annotations

import logging
import logging.config

__all__ = ["LOGGER_NAME", "configure_logging"]

LOGGER_NAME = "ingest_merge"


def configure_logging(level: str) -> logging.Logger:
    """Send the service and server error logs to stdout as JSON, and return the service logger."""
    handler = {
        "class": "logging.StreamHandler",
        "stream": "ext://sys.stdout",
        "formatter": "json",
        "filters": ["request_id"],
    }
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "filters": {
                "request_id": {
                    "()": "asgi_correlation_id.CorrelationIdFilter",
                    "uuid_length": 32,
                    "default_value": "-",
                }
            },
            "formatters": {
                "json": {
                    "()": "pythonjsonlogger.json.JsonFormatter",
                    "fmt": "%(asctime)s %(levelname)s %(name)s %(message)s %(correlation_id)s",
                    "rename_fields": {
                        "asctime": "time",
                        "levelname": "level",
                        "name": "logger",
                        "correlation_id": "request_id",
                    },
                }
            },
            "handlers": {"stdout": handler},
            "loggers": {
                LOGGER_NAME: {"handlers": ["stdout"], "level": level, "propagate": False},
                "uvicorn.error": {"handlers": ["stdout"], "level": level, "propagate": False},
            },
        }
    )
    return logging.getLogger(LOGGER_NAME)
