from __future__ import annotations

import datetime as dt

import pytest

from ingest_merge.domain.errors import MemberNotFoundError
from ingest_merge.domain.member_service import MemberService
from ingest_merge.domain.merge import build_golden
from ingest_merge.domain.models import GoldenView, StatusReport
from tests.unit.domain.factories import member

pytestmark = pytest.mark.anyio

NOW = dt.datetime(2026, 12, 15, tzinfo=dt.UTC)


class FakeReader:
    def __init__(self, views: list[GoldenView]) -> None:
        self.views = views
        self.paging: tuple[str, int, int] | None = None

    async def lookup(self, tenant: str, member_key: str) -> GoldenView | None:
        return next((v for v in self.views if member_key in v.member_keys), None)

    async def by_care_manager(
        self, tenant: str, care_manager: str, limit: int, offset: int
    ) -> list[GoldenView]:
        self.paging = (care_manager, limit, offset)
        return self.views

    async def contactable(self, tenant: str, care_manager: str) -> list[GoldenView]:
        return [v for v in self.views if not v.fields.do_not_contact]

    async def status(self, tenant: str) -> StatusReport:
        return StatusReport(counts={"golden_records": len(self.views)}, runs=[], flags=[],
                            rejects=[], review_candidates=[])  # fmt: skip


def _view(golden_id: int, key: str, **overrides: object) -> GoldenView:
    return GoldenView(golden_id, build_golden([member(member_key=key, **overrides)]), (key,))


def _service(views: list[GoldenView]) -> tuple[MemberService, FakeReader]:
    reader = FakeReader(views)
    return MemberService(reader, clock=lambda: NOW), reader


async def test_lookup_of_an_unknown_member_raises_member_not_found() -> None:
    service, _ = _service([_view(1, "A-1")])
    with pytest.raises(MemberNotFoundError, match="No member"):
        await service.lookup("t", "NOPE")


async def test_lookup_returns_the_view_that_holds_the_key() -> None:
    service, _ = _service([_view(1, "A-1"), _view(2, "B-2")])
    assert (await service.lookup("t", "B-2")).golden_id == 2


async def test_worklist_orders_by_score_then_by_id() -> None:
    views = [
        _view(3, "C-3", risk_level="Low"),
        _view(1, "A-1", risk_level="High"),
        _view(2, "B-2", risk_level="High"),
    ]
    service, _ = _service(views)
    ranked = await service.worklist("t", "Huang J.", limit=10)
    assert [r.view.golden_id for r in ranked] == [1, 2, 3]
    assert [r.rank for r in ranked] == [1, 2, 3]


async def test_worklist_applies_the_limit() -> None:
    service, _ = _service([_view(i, f"K-{i}") for i in range(1, 6)])
    assert len(await service.worklist("t", "Huang J.", limit=2)) == 2


async def test_worklist_leaves_out_do_not_contact_records() -> None:
    service, _ = _service([_view(1, "A-1", deceased=True), _view(2, "B-2")])
    assert [r.view.golden_id for r in await service.worklist("t", "Huang J.", limit=10)] == [2]


async def test_search_passes_paging_to_the_reader() -> None:
    service, reader = _service([_view(1, "A-1")])
    await service.search("t", "Huang J.", limit=5, offset=10)
    assert reader.paging == ("Huang J.", 5, 10)


async def test_status_comes_from_the_reader() -> None:
    service, _ = _service([_view(1, "A-1")])
    assert (await service.status("t")).counts == {"golden_records": 1}
