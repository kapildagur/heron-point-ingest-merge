from __future__ import annotations

from typing import Any

import pytest

from ingest_merge.config import load_settings
from ingest_merge.main import create_app
from ingest_merge.schemas.admin import StatusOut
from ingest_merge.schemas.deadlines import DeadlineLoadOut
from ingest_merge.schemas.examples import (
    INGEST_EXPECTED_STATUS,
    INGEST_PAGE_EXAMPLES,
    LOOKUP_EXAMPLES,
    LOOKUP_EXPECTED_STATUS,
    PROBLEM_EXAMPLES,
)
from ingest_merge.schemas.health import HealthStatus
from ingest_merge.schemas.ingest import MemberRowIn, PageIn, RunOut
from ingest_merge.schemas.members import (
    GoldenOut,
    LookupRequest,
    MemberPage,
    TodaysTwentyOut,
    WorklistEntry,
)
from ingest_merge.schemas.problem import Problem

pytestmark = pytest.mark.usefixtures("service_env")

MODELS = [
    PageIn, LookupRequest, RunOut, GoldenOut, WorklistEntry, MemberPage, StatusOut, Problem,
    HealthStatus, DeadlineLoadOut, TodaysTwentyOut,
]  # fmt: skip
PROBLEM = "application/problem+json"


@pytest.fixture
def document() -> dict[str, Any]:
    return create_app(load_settings()).openapi()


def _operations(document: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    return [
        (method.upper(), path, operation)
        for path, methods in document["paths"].items()
        for method, operation in methods.items()
    ]


def test_the_openapi_document_has_no_free_form_objects(document: dict[str, Any]) -> None:
    free_form = []
    for name, schema in document["components"]["schemas"].items():
        candidates = {name: schema} | {
            f"{name}.{prop}": value for prop, value in schema.get("properties", {}).items()
        }
        free_form += [
            label
            for label, value in candidates.items()
            if value.get("type") == "object" and "properties" not in value
        ]
    assert free_form == []


def test_every_field_of_every_body_model_has_a_description(document: dict[str, Any]) -> None:
    missing = [
        f"{name}.{prop}"
        for name, schema in document["components"]["schemas"].items()
        for prop, value in schema.get("properties", {}).items()
        if not value.get("description")
    ]
    assert missing == []


def test_every_operation_has_a_documented_success_body(document: dict[str, Any]) -> None:
    missing = []
    for method, path, operation in _operations(document):
        success = [r for code, r in operation["responses"].items() if code.startswith("2")]
        if not success or not all(r.get("content") for r in success):
            missing.append(f"{method} {path}")
    assert missing == []


def test_every_protected_operation_documents_401_500_and_503(document: dict[str, Any]) -> None:
    missing = []
    for method, path, operation in _operations(document):
        if "security" not in operation:
            continue
        codes = set(operation["responses"])
        missing += [f"{method} {path}: no {c}" for c in ("401", "500", "503") if c not in codes]
        challenge = operation["responses"].get("401", {}).get("headers", {})
        if "WWW-Authenticate" not in challenge:
            missing.append(f"{method} {path}: 401 without its challenge header")
    assert missing == []


def test_every_operation_with_input_documents_422(document: dict[str, Any]) -> None:
    missing = [
        f"{method} {path}"
        for method, path, operation in _operations(document)
        if (operation.get("parameters") or operation.get("requestBody"))
        and "422" not in operation["responses"]
    ]
    assert missing == []


def test_every_error_response_is_a_problem_document_with_an_example(
    document: dict[str, Any],
) -> None:
    problems = []
    for method, path, operation in _operations(document):
        if path.startswith("/health"):
            continue
        for code, response in operation["responses"].items():
            if int(code) < 400:
                continue
            content = response.get("content", {})
            if PROBLEM not in content or "example" not in content[PROBLEM]:
                problems.append(f"{method} {path} {code}")
            if set(content) - {PROBLEM}:
                problems.append(f"{method} {path} {code}: other media types")
    assert problems == []


def test_every_request_body_has_named_examples_for_success_and_failure(
    document: dict[str, Any],
) -> None:
    for path in ("/v1/ingest/pages", "/v1/members/lookup"):
        content = document["paths"][path]["post"]["requestBody"]["content"]["application/json"]
        names = set(content["examples"])
        expected = INGEST_EXPECTED_STATUS if "ingest" in path else LOOKUP_EXPECTED_STATUS
        assert names == set(expected)
        assert {200, 422} <= set(expected.values())


@pytest.mark.parametrize("model", MODELS)
def test_the_example_in_every_model_schema_validates_against_the_model(model: Any) -> None:
    examples = model.model_json_schema()["examples"]
    assert examples
    for example in examples:
        model.model_validate(example)


def test_every_member_row_field_documents_its_type_and_an_example() -> None:
    for name, prop in MemberRowIn.model_json_schema()["properties"].items():
        assert prop["type"], name
        assert prop["examples"], name


def test_the_ingest_examples_that_should_pass_are_valid_pages() -> None:
    for name, example in INGEST_PAGE_EXAMPLES.items():
        if INGEST_EXPECTED_STATUS[name] == 200:
            PageIn.model_validate(example["value"])


def test_the_lookup_examples_that_should_pass_are_valid_requests() -> None:
    for name, example in LOOKUP_EXAMPLES.items():
        if LOOKUP_EXPECTED_STATUS[name] == 200:
            LookupRequest.model_validate(example["value"])


@pytest.mark.parametrize("status", sorted(PROBLEM_EXAMPLES))
def test_every_problem_example_validates_against_the_problem_model(status: int) -> None:
    assert Problem.model_validate(PROBLEM_EXAMPLES[status]).status == status
