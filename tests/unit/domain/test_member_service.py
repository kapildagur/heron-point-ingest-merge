from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

import pytest

from ingest_merge.domain.errors import MemberNotFoundError
from ingest_merge.domain.member_service import RANKING_VERSION, MemberService
from ingest_merge.domain.merge import build_golden
from ingest_merge.domain.models import GoldenView, StatusReport
from ingest_merge.domain.ranking import RankingWeights
from tests.unit.domain.factories import member

if TYPE_CHECKING:
    from collections.abc import Sequence

pytestmark = pytest.mark.anyio

NOW = dt.datetime(2026, 12, 15, tzinfo=dt.UTC)


class FakeReader:
    def __init__(
        self, views: list[GoldenView], deadlines: dict[int, dict[str, dt.date]] | None = None
    ) -> None:
        self.views = views
        self.deadlines = deadlines or {}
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

    async def deadlines_for(
        self, tenant: str, golden_ids: Sequence[int]
    ) -> dict[int, dict[str, dt.date]]:
        return {i: self.deadlines[i] for i in golden_ids if i in self.deadlines}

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


TODAY = dt.date(2026, 12, 23)
SOON = dt.date(2027, 1, 14)  # 22 days away


def _todays(
    views: list[GoldenView], deadlines: dict[int, dict[str, dt.date]], **options: object
) -> MemberService:
    reader = FakeReader(views, deadlines)
    weights = RankingWeights(**options)  # type: ignore[arg-type]  # keyword options of the weights
    return MemberService(reader, weights, clock=lambda: NOW)


async def test_todays_20_ranks_an_urgent_gap_above_an_otherwise_equal_member() -> None:
    views = [_view(1, "A-1"), _view(2, "B-2")]
    service = _todays(views, {2: {"CBP": SOON}})
    result = await service.todays_20("t", "Huang J.", as_of=TODAY)
    assert [e.view.golden_id for e in result.items] == [2, 1]
    assert [g.measure for g in result.items[0].urgent_gaps] == ["CBP"]
    assert result.items[0].urgent_gaps[0].days_left == 22


async def test_todays_20_never_includes_a_do_not_contact_record_even_with_an_urgent_deadline() -> (
    None
):
    views = [_view(1, "A-1", deceased=True), _view(2, "B-2")]
    service = _todays(views, {1: {"CBP": SOON}})
    result = await service.todays_20("t", "Huang J.", as_of=TODAY)
    assert [e.view.golden_id for e in result.items] == [2]


async def test_todays_20_ignores_a_deadline_for_a_gap_that_is_not_open() -> None:
    views = [_view(1, "A-1", open_gaps=("CBP",))]
    service = _todays(views, {1: {"COL-E": SOON}})
    entry = (await service.todays_20("t", "Huang J.", as_of=TODAY)).items[0]
    assert entry.urgent_gaps == ()


async def test_inside_the_closing_group_the_worklist_score_decides() -> None:
    views = [
        _view(1, "A-1", risk_level="Low", open_gaps=("CBP",)),
        _view(2, "B-2", risk_level="High", open_gaps=("CBP",)),
        _view(3, "C-3", risk_level="Very High", open_gaps=("CBP",)),
    ]
    service = _todays(views, {1: {"CBP": SOON}, 2: {"CBP": SOON}})
    items = (await service.todays_20("t", "Huang J.", as_of=TODAY)).items
    assert [e.view.golden_id for e in items] == [2, 1, 3]


async def test_an_overdue_deadline_adds_nothing_and_is_reported() -> None:
    views = [_view(1, "A-1")]
    service = _todays(views, {1: {"CBP": dt.date(2026, 12, 1)}})
    entry = (await service.todays_20("t", "Huang J.", as_of=TODAY)).items[0]
    assert entry.urgent_gaps == ()
    assert [g.measure for g in entry.overdue_gaps] == ["CBP"]


async def test_todays_20_returns_at_most_the_limit_and_states_the_day_and_the_rule() -> None:
    service = _todays([_view(i, f"K-{i}") for i in range(1, 30)], {})
    result = await service.todays_20("t", "Huang J.", as_of=TODAY, limit=20)
    assert len(result.items) == 20
    assert (result.as_of, result.ranking, result.limit) == (TODAY, RANKING_VERSION, 20)


async def test_turning_the_bucket_off_gives_the_worklist_order() -> None:
    views = [_view(1, "A-1", risk_level="Low"), _view(2, "B-2", risk_level="Moderate")]
    deadlines = {1: {"CBP": SOON}}
    off = _todays(views, deadlines, deadline_first=False)
    on = _todays(views, deadlines)
    worklist = [r.view.golden_id for r in await off.worklist("t", "Huang J.", limit=20)]
    without = await off.todays_20("t", "Huang J.", as_of=TODAY)
    with_bucket = await on.todays_20("t", "Huang J.", as_of=TODAY)
    assert [e.view.golden_id for e in without.items] == worklist == [2, 1]
    assert [e.view.golden_id for e in with_bucket.items] == [1, 2]


async def test_a_low_risk_member_with_a_closing_gap_outranks_a_very_high_risk_one() -> None:
    views = [_view(1, "A-1", risk_level="Low"), _view(2, "B-2", risk_level="Very High")]
    service = _todays(views, {1: {"CBP": SOON}})
    items = (await service.todays_20("t", "Huang J.", as_of=TODAY)).items
    assert [e.view.golden_id for e in items] == [1, 2]


async def test_the_score_does_not_include_the_deadline() -> None:
    views = [_view(1, "A-1")]
    service = _todays(views, {1: {"CBP": SOON}})
    entry = (await service.todays_20("t", "Huang J.", as_of=TODAY)).items[0]
    worklist = (await service.worklist("t", "Huang J.", limit=20))[0]
    assert entry.score == worklist.score


async def test_todays_20_pins_the_order_of_a_known_set() -> None:
    views = [
        _view(1, "A-1", risk_level="Moderate", open_gaps=("CBP",)),
        _view(2, "B-2", risk_level="Low", open_gaps=("CBP", "COL-E")),
        _view(3, "C-3", risk_level="High", open_gaps=("CBP",)),
        _view(4, "D-4", risk_level="Moderate", open_gaps=("COL-E",)),
    ]
    deadlines = {2: {"CBP": SOON, "COL-E": SOON}, 4: {"COL-E": dt.date(2027, 1, 5)}}
    service = _todays(views, deadlines)
    items = (await service.todays_20("t", "Huang J.", as_of=TODAY)).items
    assert [(e.view.golden_id, e.score) for e in items] == [
        (4, 28.0),
        (2, 23.0),
        (3, 38.0),
        (1, 28.0),
    ]
