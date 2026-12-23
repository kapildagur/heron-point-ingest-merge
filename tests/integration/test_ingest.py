from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

from tests.data import page, row

if TYPE_CHECKING:
    from tests.integration.conftest import Api


def _three_members() -> list[dict[str, object]]:
    return [
        row("A-1", "Ana", "Rivera", birth_year=1960, phone="(414) 555-0111"),
        row("A-2", "Ben", "Stone", birth_year=1970, phone="(414) 555-0222"),
        row("A-3", "Cara", "Young", birth_year=1980, phone="(414) 555-0333"),
    ]


def test_a_new_page_inserts_every_row(api: Api) -> None:
    summary = api.ingest(page(_three_members()))
    assert (summary["received"], summary["inserted"], summary["rejected"]) == (3, 3, 0)
    assert summary["replay"] is False


def test_replaying_a_page_creates_no_duplicate_and_changes_no_count(api: Api) -> None:
    api.ingest(page(_three_members()))
    before = api.lookup("A-2").json()
    again = api.ingest(page(_three_members()))
    assert (again["inserted"], again["updated"], again["unchanged"]) == (0, 0, 3)
    assert again["replay"] is True
    assert api.lookup("A-2").json() == before
    status = api.client.get("/v1/admin/status", headers=api.headers).json()
    assert status["counts"]["source_members"] == 3
    assert status["counts"]["golden_records"] == 3


def test_two_concurrent_ingests_of_the_same_page_leave_one_copy_of_each_row(api: Api) -> None:
    document = page(_three_members())
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: api.ingest(document), range(2)))
    assert sum(r["inserted"] for r in results) == 3
    status = api.client.get("/v1/admin/status", headers=api.headers).json()
    assert status["counts"]["source_members"] == 3


def test_an_older_snapshot_never_overwrites_a_newer_one(api: Api) -> None:
    api.ingest(page([row("A-1", care_manager="Newer N.")], snapshot="2026-12-15"))
    stale = api.ingest(page([row("A-1", care_manager="Older O.")], snapshot="2026-11-01"))
    assert stale["unchanged"] == 1
    assert api.lookup("A-1").json()["care_manager"] == "Newer N."


def test_a_newer_snapshot_updates_the_row(api: Api) -> None:
    api.ingest(page([row("A-1", care_manager="Older O.")], snapshot="2026-11-01"))
    newer = api.ingest(page([row("A-1", care_manager="Newer N.")], snapshot="2026-12-15"))
    assert newer["updated"] == 1
    assert api.lookup("A-1").json()["care_manager"] == "Newer N."


def test_a_row_without_a_usable_key_is_rejected_and_the_rest_are_kept(api: Api) -> None:
    rows = [row("A-1"), {"first_name": "No", "last_name": "Key"}, row("bad key!")]
    summary = api.ingest(page(rows))
    assert (summary["inserted"], summary["rejected"]) == (1, 2)
    rejects = api.client.get("/v1/admin/status", headers=api.headers).json()["rejects"]
    assert {r["reason"] for r in rejects} == {"invalid_member_key"}


def test_a_bad_phone_keeps_the_member_with_a_null_phone_and_a_flag(api: Api) -> None:
    summary = api.ingest(page([row("A-1", phone="N/A")]))
    assert summary["flagged"] == 1
    assert api.lookup("A-1").json()["phone"] is None
    flags = api.client.get("/v1/admin/status", headers=api.headers).json()["flags"]
    assert {"flag": "invalid_phone", "members": 1} in flags


def test_an_unreadable_deceased_date_still_blocks_contact(api: Api) -> None:
    api.ingest(page([row("A-1", deceased="last spring")]))
    assert api.lookup("A-1").json()["do_not_contact"] is True


def test_logs_carry_no_member_data(api: Api) -> None:
    captured: list[str] = []

    class Capture(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            captured.append(record.getMessage())

    handler = Capture()
    logger = logging.getLogger("ingest_merge")
    logger.addHandler(handler)
    try:
        api.ingest(page([row("A-1", "Zebulon", "Quimby", phone="(414) 555-0999")]))
        api.lookup("A-1")
    finally:
        logger.removeHandler(handler)
    text = " ".join(captured)
    assert "ingest run" in text
    for secret in ("Zebulon", "Quimby", "5550999", "A-1"):
        assert secret not in text


def test_a_page_without_a_snapshot_date_is_refused(api: Api) -> None:
    response = api.client.post("/v1/ingest/pages", json={"data": []}, headers=api.headers)
    assert response.status_code == 422
    assert response.json()["errors"][0]["loc"] == ["body", "snapshot_date"]


def test_a_page_with_too_many_rows_is_refused(api: Api) -> None:
    rows = [row(f"K-{i}") for i in range(501)]
    response = api.client.post("/v1/ingest/pages", json=page(rows), headers=api.headers)
    assert response.status_code == 422
    error = response.json()["errors"][0]
    assert error["loc"] == ["body", "data"]
    assert "500" in error["msg"]


def test_an_empty_page_is_a_valid_run(api: Api) -> None:
    assert api.ingest(page([]))["received"] == 0


def test_a_body_that_is_not_an_object_is_refused(api: Api) -> None:
    response = api.client.post("/v1/ingest/pages", json=[1, 2], headers=api.headers)
    assert response.status_code == 422


def test_a_body_over_the_size_limit_is_refused_with_413(api: Api) -> None:
    response = api.client.post(
        "/v1/ingest/pages",
        content=b" " * 2_000_001,
        headers={**api.headers, "Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.headers["content-type"] == "application/problem+json"


def test_a_streamed_body_over_the_size_limit_is_refused_with_413(api: Api) -> None:
    chunks = (b" " * 1_000_000 for _ in range(3))
    response = api.client.post(
        "/v1/ingest/pages",
        content=chunks,
        headers={**api.headers, "Content-Type": "application/json"},
    )
    assert response.status_code == 413


def test_replaying_a_page_does_not_count_its_flags_twice(api: Api) -> None:
    document = page([row("A-1", phone="N/A"), row("B-2", "Ben", "Stone", birth_year=1970)])
    api.ingest(document)
    api.ingest(document)
    flags = api.client.get("/v1/admin/status", headers=api.headers).json()["flags"]
    assert flags == [{"flag": "invalid_phone", "members": 1}]
