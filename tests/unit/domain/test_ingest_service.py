from __future__ import annotations

import pytest

from ingest_merge.domain.ingest_service import IngestService
from ingest_merge.domain.page import parse_page
from tests.data import page, row
from tests.unit.domain.factories import NAMES
from tests.unit.domain.fakes import InMemoryBackend, golden_count, stored_keys

pytestmark = pytest.mark.anyio

TENANT = "heron-point"


def _service() -> tuple[IngestService, InMemoryBackend]:
    backend = InMemoryBackend()
    return IngestService(backend, NAMES), backend


async def test_a_replayed_page_changes_no_member_and_is_marked_as_a_replay() -> None:
    service, backend = _service()
    document = page([row("A-1", "Ana", "Rivera"), row("B-2", "Ben", "Stone", birth_year=1970)])
    first = await service.ingest_page(TENANT, parse_page(document))
    again = await service.ingest_page(TENANT, parse_page(document))
    assert (first.inserted, first.replay) == (2, False)
    assert (again.inserted, again.updated, again.unchanged, again.replay) == (0, 0, 2, True)
    assert golden_count(backend) == 2


async def test_a_row_without_a_key_is_rejected_and_the_rest_are_stored() -> None:
    service, backend = _service()
    summary = await service.ingest_page(
        TENANT, parse_page(page([row("A-1"), {"first_name": "No", "last_name": "Key"}]))
    )
    assert (summary.inserted, summary.rejected) == (1, 1)
    assert backend.runs[0].rejects == ((1, "invalid_member_key"),)
    assert stored_keys(backend) == ["A-1"]


async def test_nickname_variants_are_assigned_to_one_golden_record() -> None:
    service, backend = _service()
    await service.ingest_page(TENANT, parse_page(page([row("A-1", "Michael"), row("B-2", "Mike")])))
    assert golden_count(backend) == 1
    golden = next(iter(backend.goldens.values()))
    assert golden is not None
    assert golden.member_count == 2


async def test_a_near_match_is_recorded_for_review_and_not_merged() -> None:
    service, backend = _service()
    await service.ingest_page(
        TENANT, parse_page(page([row("A-1", "Michael"), row("B-2", "Stanley")]))
    )
    assert golden_count(backend) == 2
    assert backend.candidates == {(TENANT, "A-1", "B-2", "first_names_differ")}


async def test_an_older_snapshot_is_ignored() -> None:
    service, backend = _service()
    await service.ingest_page(
        TENANT, parse_page(page([row("A-1", care_manager="New N.")], snapshot="2026-12-15"))
    )
    stale = await service.ingest_page(
        TENANT, parse_page(page([row("A-1", care_manager="Old O.")], snapshot="2026-11-01"))
    )
    assert stale.unchanged == 1
    assert backend.members[(TENANT, "A-1")].care_manager == "New N."


async def test_a_failure_inside_the_unit_of_work_stores_no_run_and_no_member() -> None:
    service, backend = _service()
    backend.fail_on_record_run = True
    with pytest.raises(RuntimeError, match="went away"):
        await service.ingest_page(TENANT, parse_page(page([row("A-1")])))
    assert backend.members == {}
    assert backend.runs == []
