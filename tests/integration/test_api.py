from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from ingest_merge.schemas.examples import (
    INGEST_EXPECTED_STATUS,
    INGEST_PAGE_EXAMPLES,
    LOOKUP_EXAMPLES,
    LOOKUP_EXPECTED_STATUS,
)
from tests.data import page, row

if TYPE_CHECKING:
    from tests.integration.conftest import Api

PROTECTED = [
    ("post", "/v1/ingest/pages"),
    ("post", "/v1/members/lookup"),
    ("get", "/v1/members?care_manager=x"),
    ("get", "/v1/care-managers/x/worklist"),
    ("get", "/v1/admin/status"),
]


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_a_request_without_a_credential_is_refused(api: Api, method: str, path: str) -> None:
    response = api.client.request(method, path, json={})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_a_wrong_token_is_refused(api: Api) -> None:
    response = api.client.post(
        "/v1/members/lookup",
        json={"member_key": "A-1"},
        headers={"Authorization": "Bearer not-the-token-at-all-0000"},
    )
    assert response.status_code == 401


def test_one_tenant_cannot_see_another_tenants_member(api: Api) -> None:
    api.ingest(page([row("A-1")]))
    assert api.lookup("A-1").status_code == 200
    assert api.lookup("A-1", other=True).status_code == 404


def test_the_same_key_in_two_tenants_stays_separate(api: Api) -> None:
    api.ingest(page([row("A-1", care_manager="Mine M.")]))
    api.ingest(page([row("A-1", care_manager="Theirs T.")]), other=True)
    assert api.lookup("A-1").json()["care_manager"] == "Mine M."
    assert api.lookup("A-1", other=True).json()["care_manager"] == "Theirs T."


def test_an_unknown_member_returns_404(api: Api) -> None:
    assert api.lookup("NOPE-1").status_code == 404


@pytest.mark.parametrize("key", ["", "has space", "x" * 65, "a/b"])
def test_a_malformed_key_is_refused_before_any_query(api: Api, key: str) -> None:
    assert api.lookup(key).status_code == 422


def test_the_member_key_is_never_part_of_the_lookup_url(api: Api) -> None:
    response = api.client.get("/v1/members/A-1", headers=api.headers)
    assert response.status_code == 404


def test_search_filters_by_care_manager_and_pages(api: Api) -> None:
    rows = [row(f"K-{i}", f"Name{i}", f"Last{i}", birth_year=1950 + i) for i in range(5)]
    rows.append(row("Z-1", "Zed", "Other", birth_year=1999, care_manager="Else E."))
    api.ingest(page(rows))
    first = api.client.get(
        "/v1/members", params={"care_manager": "Huang J.", "limit": 2}, headers=api.headers
    ).json()
    second = api.client.get(
        "/v1/members",
        params={"care_manager": "Huang J.", "limit": 2, "offset": 2},
        headers=api.headers,
    ).json()
    assert len(first["items"]) == 2
    assert {m["golden_id"] for m in first["items"]}.isdisjoint(
        {m["golden_id"] for m in second["items"]}
    )


def test_search_requires_a_care_manager(api: Api) -> None:
    assert api.client.get("/v1/members", headers=api.headers).status_code == 422


def test_the_worklist_ranks_higher_risk_and_more_gaps_first(api: Api) -> None:
    api.ingest(
        page(
            [
                row("L-1", "Low", "One", birth_year=1951, risk="Low", gaps=("CBP",)),
                row("H-1", "High", "Two", birth_year=1952, risk="Very High", gaps=("CBP", "COL-E")),
                row("M-1", "Mid", "Three", birth_year=1953, risk="Moderate", gaps=("CBP",)),
            ]
        )
    )
    keys = [entry["member_keys"][0] for entry in api.worklist("Huang J.")]
    assert keys == ["H-1", "M-1", "L-1"]


def test_the_worklist_excludes_deceased_and_opted_out_members(api: Api) -> None:
    api.ingest(
        page(
            [
                row("OK-1", "Fine", "Person", birth_year=1951),
                row(
                    "DEC-1", "Late", "Person", birth_year=1952, deceased="2026-12-05", opt_out="no"
                ),
                row("OPT-1", "Opted", "Person", birth_year=1953, opt_out="Y"),
            ]
        )
    )
    assert [e["member_keys"][0] for e in api.worklist("Huang J.")] == ["OK-1"]


def test_a_blank_opt_out_is_listed_with_a_note_and_ranks_below_a_recorded_no(api: Api) -> None:
    api.ingest(
        page(
            [
                row("NO-1", "Known", "Consent", birth_year=1951, opt_out="no"),
                row("UN-1", "Blank", "Consent", birth_year=1952, opt_out=""),
            ]
        )
    )
    entries = api.worklist("Huang J.")
    assert [e["member_keys"][0] for e in entries] == ["NO-1", "UN-1"]
    assert "consent_unknown" in entries[1]["notes"]


def test_a_wrong_number_and_a_missing_phone_are_marked_on_the_worklist(api: Api) -> None:
    api.ingest(
        page(
            [
                row(
                    "W-1",
                    "Wrong",
                    "Number",
                    birth_year=1951,
                    outcome="wrong_number",
                    contact="2026-08-01T10:00:00Z",
                ),
                row("P-1", "No", "Phone", birth_year=1952, phone=None),
            ]
        )
    )
    notes = {e["member_keys"][0]: e["notes"] for e in api.worklist("Huang J.")}
    assert "wrong_number" in notes["W-1"]
    assert "phone_missing" in notes["P-1"]


def test_the_worklist_limit_is_applied(api: Api) -> None:
    api.ingest(page([row(f"K-{i}", f"N{i}", f"L{i}", birth_year=1950 + i) for i in range(4)]))
    assert len(api.worklist("Huang J.", limit=2)) == 2


def test_the_worklist_of_an_unknown_care_manager_is_empty(api: Api) -> None:
    assert api.worklist("Nobody N.") == []


def test_a_care_manager_name_with_accents_works_in_the_path(api: Api) -> None:
    api.ingest(page([row("A-1", care_manager="Engström K.")]))
    assert len(api.worklist("Engström K.")) == 1


def test_the_status_page_asks_for_basic_credentials(api: Api) -> None:
    response = api.client.get("/admin/status")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Basic"


def test_the_status_page_shows_runs_and_rejects_for_the_tenant(api: Api) -> None:
    api.ingest(page([row("A-1"), {"member_key": ""}]))
    response = api.client.get("/admin/status", auth=(api.tenant, api.token))
    assert response.status_code == 200
    assert "Ingest runs" in response.text
    assert "invalid_member_key" in response.text


def test_the_status_page_refuses_another_tenants_token(api: Api) -> None:
    other_token = api.other_headers["Authorization"].removeprefix("Bearer ")
    response = api.client.get("/admin/status", auth=(api.tenant, other_token))
    assert response.status_code == 401


def test_every_named_example_does_what_it_says(api: Api) -> None:
    for name, example in INGEST_PAGE_EXAMPLES.items():
        response = api.client.post("/v1/ingest/pages", json=example["value"], headers=api.headers)
        assert response.status_code == INGEST_EXPECTED_STATUS[name], name
    merged = api.lookup("SYN-M-812682").json()
    assert merged["member_keys"] == ["SYN-M-313148", "SYN-M-812682"]
    assert merged["do_not_contact"] is True
    assert api.lookup("SYN-M-311024").json()["do_not_contact"] is True
    assert [e["member_keys"] for e in api.worklist("Huang J.")] == [
        ["SYN-M-696552"],
        ["SYN-M-382063"],
    ]
    for name, example in LOOKUP_EXAMPLES.items():
        response = api.client.post("/v1/members/lookup", json=example["value"], headers=api.headers)
        assert response.status_code == LOOKUP_EXPECTED_STATUS[name], name
