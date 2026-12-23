"""The read use cases: lookup, search, worklist and status."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

from ingest_merge.domain.errors import MemberNotFoundError
from ingest_merge.domain.models import RankedMember
from ingest_merge.domain.ranking import RankingWeights, score

if TYPE_CHECKING:
    from collections.abc import Callable

    from ingest_merge.domain.models import GoldenView, StatusReport
    from ingest_merge.domain.ports import MemberReader

__all__ = ["MemberService"]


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

    async def status(self, tenant: str) -> StatusReport:
        """Return the ingest status of the tenant."""
        return await self._reader.status(tenant)
