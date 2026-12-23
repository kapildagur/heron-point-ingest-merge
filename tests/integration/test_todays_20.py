from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ingest_merge.schemas.examples import DEADLINE_CSV_EXAMPLES, DEADLINE_EXPECTED_STATUS
from tests.data import page, row

if TYPE_CHECKING:
    from tests.integration.conftest import Api

AS_OF = "2026-12-23"
HEADER = "member_key,measure,close_by\n"


def _load(api: Api, text: str, *, other: bool = False) -> Any:
    headers = {**(api.other_headers if other else api.headers), "Content-Type": "text/csv"}
    return api.client.post("/v1/ingest/gap-deadlines", content=text.encode(), headers=headers)


def _todays(api: Api, care_manager: str = "Huang J.", **params: str | int) -> dict[str, Any]:
    response = api.client.get(
        f"/v1/care-managers/{care_manager}/todays-20",
        params={"as_of": AS_OF, **params},
        headers=api.headers,
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


def _keys(result: dict[str, Any]) -> list[str]:
    return [item["member_keys"][0] for item in result["items"]]


def _members(api: Api) -> None:
    api.ingest(
        page(
            [
                row("PLAIN-1", "Plain", "One", birth_year=1951, risk="Moderate"),
                row("SOON-1", "Soon", "Two", birth_year=1952, risk="Low"),
                row("DEAD-1", "Late", "Three", birth_year=1953, deceased="2026-12-05"),
                row("OPT-1", "Opted", "Four", birth_year=1954, opt_out="yes"),
            ]
        )
    )


def test_loading_the_deadlines_file_reports_each_outcome_and_each_problem(api: Api) -> None:
    api.ingest(page([row("A-1")]))
    text = (
        HEADER
        + "A-1,CBP,2027-01-14\nA-1,CBP,2027-01-14\nGHOST-1,CBP,2027-01-06\nA-1,COL-E,01/19/2027\n"
    )
    body = _load(api, text).json()
    assert (body["received"], body["inserted"], body["rejected"], body["unknown_members"]) == (
        4,
        2,
        1,
        1,
    )
    assert body["rejects"] == [{"row": 4, "reason": "invalid_close_by"}]


def test_loading_the_same_deadlines_file_again_changes_nothing(api: Api) -> None:
    api.ingest(page([row("A-1")]))
    text = HEADER + "A-1,CBP,2027-01-14\n"
    _load(api, text)
    again = _load(api, text).json()
    assert (again["inserted"], again["updated"], again["unchanged"]) == (0, 0, 1)


def test_a_changed_deadline_date_moves_a_member_out_of_the_urgent_window(api: Api) -> None:
    _members(api)
    _load(api, HEADER + "SOON-1,CBP,2027-01-14\n")
    assert _todays(api)["items"][0]["urgent_gaps"][0]["days_left"] == 22
    changed = _load(api, HEADER + "SOON-1,CBP,2027-03-01\n").json()
    assert changed["updated"] == 1
    assert all(item["urgent_gaps"] == [] for item in _todays(api)["items"])


def test_todays_20_weights_a_closing_gap_and_keeps_every_existing_rule(api: Api) -> None:
    _members(api)
    assert _keys(_todays(api)) == ["PLAIN-1", "SOON-1"]
    _load(api, HEADER + "SOON-1,CBP,2027-01-14\nDEAD-1,CBP,2027-01-05\nOPT-1,CBP,2027-01-06\n")
    result = _todays(api)
    assert _keys(result) == ["SOON-1", "PLAIN-1"]
    assert result["items"][0]["urgent_gaps"] == [
        {"measure": "CBP", "close_by": "2027-01-14", "days_left": 22}
    ]


def test_a_deadline_never_brings_back_a_deceased_or_opted_out_member(api: Api) -> None:
    _members(api)
    _load(api, HEADER + "DEAD-1,CBP,2027-01-05\nOPT-1,CBP,2027-01-06\n")
    assert _keys(_todays(api)) == ["PLAIN-1", "SOON-1"]


def test_a_deadline_for_a_closed_gap_changes_nothing(api: Api) -> None:
    _members(api)
    before = _todays(api)
    _load(api, HEADER + "SOON-1,COL-E,2027-01-14\n")
    assert _todays(api) == before


def test_the_response_names_the_day_and_the_ranking_version_and_holds_the_limit(api: Api) -> None:
    api.ingest(page([row(f"K-{i}", f"N{i}", f"L{i}", birth_year=1950 + i) for i in range(25)]))
    result = _todays(api)
    assert (result["as_of"], result["ranking"], result["limit"]) == (
        AS_OF,
        "deadline-weighted-v1",
        20,
    )
    assert len(result["items"]) == 20
    assert len(_todays(api, limit=5)["items"]) == 5


def test_a_limit_above_twenty_is_refused(api: Api) -> None:
    response = api.client.get(
        "/v1/care-managers/Huang J./todays-20", params={"limit": 21}, headers=api.headers
    )
    assert response.status_code == 422


def test_a_gap_at_29_days_is_urgent_and_one_at_30_days_is_not(api: Api) -> None:
    api.ingest(
        page([row("A-1", "Ann", "One", birth_year=1951), row("B-2", "Bo", "Two", birth_year=1952)])
    )
    _load(api, HEADER + "A-1,CBP,2027-01-21\nB-2,CBP,2027-01-22\n")
    items = {i["member_keys"][0]: i for i in _todays(api)["items"]}
    assert items["A-1"]["urgent_gaps"][0]["days_left"] == 29
    assert items["B-2"]["urgent_gaps"] == []


def test_the_existing_endpoints_answer_exactly_as_before_after_deadlines_load(api: Api) -> None:
    _members(api)
    worklist = api.worklist("Huang J.")
    lookup = api.lookup("SOON-1").json()
    search = api.client.get(
        "/v1/members", params={"care_manager": "Huang J."}, headers=api.headers
    ).json()
    _load(api, HEADER + "SOON-1,CBP,2027-01-14\n")
    assert api.worklist("Huang J.") == worklist
    assert api.lookup("SOON-1").json() == lookup
    assert (
        api.client.get(
            "/v1/members", params={"care_manager": "Huang J."}, headers=api.headers
        ).json()
        == search
    )


def test_one_tenants_deadlines_do_not_apply_to_another(api: Api) -> None:
    _members(api)
    _load(api, HEADER + "SOON-1,CBP,2027-01-14\n", other=True)
    assert all(item["urgent_gaps"] == [] for item in _todays(api)["items"])


def test_the_deadlines_endpoint_needs_a_credential(api: Api) -> None:
    response = api.client.post(
        "/v1/ingest/gap-deadlines", content=HEADER, headers={"Content-Type": "text/csv"}
    )
    assert response.status_code == 401


def test_a_deadlines_file_that_is_not_utf8_is_refused(api: Api) -> None:
    response = api.client.post(
        "/v1/ingest/gap-deadlines",
        content=b"\xff\xfe\x00",
        headers={**api.headers, "Content-Type": "text/csv"},
    )
    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"


def test_every_deadline_example_does_what_it_says(api: Api) -> None:
    api.ingest(page([row("SYN-M-660776"), row("SYN-M-382063", "Ken", "Nwosu", birth_year=1966)]))
    for name, example in DEADLINE_CSV_EXAMPLES.items():
        response = _load(api, example["value"])
        assert response.status_code == DEADLINE_EXPECTED_STATUS[name], name
    result = _todays(api)
    assert {i["member_keys"][0] for i in result["items"] if i["urgent_gaps"]} == {"SYN-M-660776"}
