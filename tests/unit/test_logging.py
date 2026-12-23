from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from asgi_correlation_id import correlation_id

from ingest_merge.logging_config import LOGGER_NAME, configure_logging

if TYPE_CHECKING:
    import pytest


def _read(capsys: pytest.CaptureFixture[str]) -> list[dict[str, str]]:
    return [json.loads(line) for line in capsys.readouterr().out.splitlines() if line]


def test_a_record_is_one_json_object_with_renamed_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO").info("hello")
    [record] = _read(capsys)
    assert record["message"] == "hello"
    assert record["level"] == "INFO"
    assert record["logger"] == LOGGER_NAME
    assert "time" in record


def test_the_request_id_is_on_every_line_and_a_dash_without_one(
    capsys: pytest.CaptureFixture[str],
) -> None:
    logger = configure_logging("INFO")
    logger.info("outside a request")
    token = correlation_id.set("abc123abc123abc123abc123abc123ab")
    try:
        logger.info("inside a request")
    finally:
        correlation_id.reset(token)
    outside, inside = _read(capsys)
    assert outside["request_id"] == "-"
    assert inside["request_id"] == "abc123abc123abc123abc123abc123ab"


def test_a_traceback_is_included_on_failure(capsys: pytest.CaptureFixture[str]) -> None:
    logger = configure_logging("INFO")
    try:
        raise ValueError("boom")
    except ValueError:
        logger.exception("failed")
    [record] = _read(capsys)
    assert "ValueError: boom" in record["exc_info"]


def test_configuring_twice_leaves_one_handler_and_the_new_level() -> None:
    configure_logging("INFO")
    logger = configure_logging("DEBUG")
    assert len(logger.handlers) == 1
    assert logger.level == logging.DEBUG
