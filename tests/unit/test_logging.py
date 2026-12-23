from __future__ import annotations

import json
import logging
import sys

from ingest_merge.infra.logging import JsonFormatter, configure_logging


def _record(message: str, *, exc: bool = False) -> logging.LogRecord:
    exc_info = None
    if exc:
        try:
            raise ValueError("boom")
        except ValueError:
            exc_info = sys.exc_info()
    return logging.LogRecord("ingest_merge", logging.INFO, "f.py", 1, message, None, exc_info)


def test_record_is_one_json_object() -> None:
    body = json.loads(JsonFormatter().format(_record("hello")))
    assert body["message"] == "hello"
    assert body["level"] == "INFO"


def test_traceback_is_included_on_failure() -> None:
    body = json.loads(JsonFormatter().format(_record("failed", exc=True)))
    assert "ValueError: boom" in body["exc"]


def test_configuring_twice_leaves_one_handler() -> None:
    configure_logging("INFO")
    logger = configure_logging("DEBUG")
    assert len(logger.handlers) == 1
    assert logger.level == logging.DEBUG
