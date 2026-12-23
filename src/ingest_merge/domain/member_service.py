"""The read use cases: lookup, search, worklist and status."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

from ingest_merge.domain.deadlines import split_gaps
from ingest_merge.domain.errors import MemberNotFoundError
from ingest_merge.domain.models import RankedMember, TodayEntry, TodaysTwenty
from ingest_merge.domain.ranking import RankingWeights, score

if TYPE_CHECKING:
    from collections.abc import Callable

    from ingest_merge.domain.models import GoldenView, StatusReport
    from ingest_merge.domain.ports import MemberReader

__all__ = ["RANKING_VERSION", "TODAYS_LIMIT", "MemberService"]

RANKING_VERSION = "deadline-bucket-v1"
TODAYS_LIMIT = 20


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


class MemberService:
    """Answers questions about golden records for one tenant at a time."""

    def __init__(
        self,
        reader: MemberReader,
        weights: RankingWeights | None = None,
        clock: Callable[[], dt.datetime] = _utc_now,
    ) -> None:
        """Rank with `weights`, and take the current time from `clock` so tests can fix it."""
        self._reader = reader
        self._weights = weights or RankingWeights()
        self._clock = clock

    async def lookup(self, tenant: str, member_key: str) -> GoldenView:
        """Return the golden record of the source member, or raise `MemberNotFoundError`."""
        view = await self._reader.lookup(tenant, member_key)
        if view is None:
            message = "No member with that key"
            raise MemberNotFoundError(message)
        return view

    async def search(
        self, tenant: str, care_manager: str, limit: int, offset: int
    ) -> list[GoldenView]:
        """List a care manager's records, including do-not-contact ones with their flag."""
        return await self._reader.by_care_manager(tenant, care_manager, limit, offset)

    async def worklist(self, tenant: str, care_manager: str, limit: int) -> list[RankedMember]:
        """Rank the contactable records, highest score first, ties broken by id."""
        views = await self._reader.contactable(tenant, care_manager)
        now = self._clock()
        scored = sorted(
            ((score(v.fields, now, self._weights), v) for v in views),
            key=lambda pair: (-pair[0], pair[1].golden_id),
        )
        return [RankedMember(v, rank, s) for rank, (s, v) in enumerate(scored[:limit], start=1)]

    async def todays_20(
        self,
        tenant: str,
        care_manager: str,
        *,
        as_of: dt.date | None = None,
        limit: int = TODAYS_LIMIT,
    ) -> TodaysTwenty:
        """Rank the contactable records, those with an urgent gap first.

        Every record with an open gap closing in under the window goes ahead of every record
        without one. Inside each group the order is the worklist order. Records that may not be
        contacted are never selected, so a deadline cannot bring one back. `as_of` fixes the day
        for a repeatable list, and turning the bucket off gives the worklist order.
        """
        views = await self._reader.contactable(tenant, care_manager)
        now = self._clock()
        day = as_of or now.date()
        if as_of is not None:
            now = dt.datetime.combine(as_of, dt.time(12), tzinfo=dt.UTC)
        deadlines = await self._reader.deadlines_for(tenant, [v.golden_id for v in views])
        scored = []
        for view in views:
            urgent, overdue = split_gaps(
                view.fields.open_gaps,
                deadlines.get(view.golden_id, {}),
                day,
                self._weights.deadline_window_days,
            )
            points = score(view.fields, now, self._weights)
            scored.append((points, view, urgent, overdue))
        first = self._weights.deadline_first
        scored.sort(key=lambda item: (not (first and item[2]), -item[0], item[1].golden_id))
        items = tuple(
            TodayEntry(view, rank, points, urgent, overdue)
            for rank, (points, view, urgent, overdue) in enumerate(scored[:limit], start=1)
        )
        return TodaysTwenty(care_manager, day, RANKING_VERSION, limit, items)

    async def status(self, tenant: str) -> StatusReport:
        """Return the ingest status of the tenant."""
        return await self._reader.status(tenant)
