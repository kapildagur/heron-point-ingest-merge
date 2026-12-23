from __future__ import annotations

import pytest

from ingest_merge.domain.deadline_service import DeadlineService
from ingest_merge.domain.errors import InvalidDeadlineFileError
from tests.unit.domain.fakes import InMemoryBackend

pytestmark = pytest.mark.anyio
HEADER = "member_key,measure,close_by\n"


async def test_loading_a_file_stores_its_rows_and_counts_each_outcome() -> None:
    backend = InMemoryBackend()
    result = await DeadlineService(backend).load(
        "t", HEADER + "A-1,CBP,2027-01-14\nbad key,CBP,2027-01-14\n"
    )
    assert (result.received, result.counts.inserted, len(result.rejects)) == (2, 1, 1)
    assert result.counts.unknown_members == 1


async def test_loading_the_same_file_again_changes_nothing() -> None:
    backend = InMemoryBackend()
    service = DeadlineService(backend)
    await service.load("t", HEADER + "A-1,CBP,2027-01-14\n")
    again = await service.load("t", HEADER + "A-1,CBP,2027-01-14\n")
    assert (again.counts.inserted, again.counts.updated, again.counts.unchanged) == (0, 0, 1)


async def test_a_changed_date_replaces_the_old_one() -> None:
    backend = InMemoryBackend()
    service = DeadlineService(backend)
    await service.load("t", HEADER + "A-1,CBP,2027-01-14\n")
    changed = await service.load("t", HEADER + "A-1,CBP,2027-02-01\n")
    assert changed.counts.updated == 1


async def test_a_file_with_the_wrong_header_stores_nothing() -> None:
    backend = InMemoryBackend()
    with pytest.raises(InvalidDeadlineFileError):
        await DeadlineService(backend).load("t", "a,b,c\n1,2,3\n")
    assert backend.deadlines == {}
