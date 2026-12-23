"""The interfaces the core needs from storage. Adapters in `infra` implement them."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from contextlib import AbstractAsyncContextManager
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    import datetime as dt

    from ingest_merge.domain.models import (
        DeadlineCounts,
        GapDeadline,
        GoldenFields,
        GoldenView,
        Neighbour,
        RunRecord,
        SourceMember,
        StatusReport,
        UpsertOutcome,
    )

__all__ = ["IngestStore", "MemberReader", "UnitOfWork"]


class IngestStore(Protocol):
    """Storage operations of one ingest transaction."""

    async def lock_tenant(self, tenant: str) -> None:
        """Serialise ingests of one tenant until the transaction ends."""

    async def has_page(self, tenant: str, content_hash: str) -> bool:
        """Return True when a page with this content was ingested before."""

    async def upsert_member(self, tenant: str, member: SourceMember) -> UpsertOutcome:
        """Store the member unless a newer snapshot is stored; say what happened."""

    async def golden_id_of(self, tenant: str, member_key: str) -> int | None:
        """Return the golden record the member belongs to, if any."""

    async def neighbours(self, tenant: str, member: SourceMember) -> list[Neighbour]:
        """Return stored members with the same last name and birth year."""

    async def add_review_candidate(
        self, tenant: str, first_key: str, second_key: str, reason: str
    ) -> None:
        """Record a pair for human review; recording it twice is harmless."""

    async def create_golden(self, tenant: str) -> int:
        """Create an empty golden record and return its id."""

    async def assign_golden(
        self, tenant: str, member_key: str, target: int, absorbed: Sequence[int]
    ) -> None:
        """Point the member and every member of the absorbed records at the target."""

    async def members_of(self, golden_id: int) -> list[SourceMember]:
        """Return the members linked to the golden record."""

    async def save_golden(self, golden_id: int, golden: GoldenFields) -> None:
        """Store the merged fields."""

    async def record_run(self, tenant: str, run: RunRecord) -> int:
        """Store the run with its flags and rejects, and return its id."""

    async def upsert_deadlines(
        self, tenant: str, deadlines: Sequence[GapDeadline]
    ) -> DeadlineCounts:
        """Store the deadlines, replacing a changed date, and count members not yet known."""


UnitOfWork = Callable[[], AbstractAsyncContextManager[IngestStore]]


class MemberReader(Protocol):
    """Read-only queries over golden records and ingest history."""

    async def lookup(self, tenant: str, member_key: str) -> GoldenView | None:
        """Return the golden record that contains the source member."""

    async def by_care_manager(
        self, tenant: str, care_manager: str, limit: int, offset: int
    ) -> list[GoldenView]:
        """Return one page of a care manager's records in a stable order."""

    async def contactable(self, tenant: str, care_manager: str) -> list[GoldenView]:
        """Return the care manager's records that are not do-not-contact."""

    async def deadlines_for(
        self, tenant: str, golden_ids: Sequence[int]
    ) -> dict[int, dict[str, dt.date]]:
        """Return, per golden record and measure, the earliest deadline of its members."""

    async def status(self, tenant: str) -> StatusReport:
        """Return counts, recent runs, flags, rejects and review candidates."""
