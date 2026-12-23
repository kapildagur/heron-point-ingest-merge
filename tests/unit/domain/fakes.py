from __future__ import annotations

import copy
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from ingest_merge.domain.models import (
    DeadlineCounts,
    GapDeadline,
    GoldenFields,
    Neighbour,
    RunRecord,
    SourceMember,
    UpsertOutcome,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Sequence


class InMemoryBackend:
    """An in-memory store that implements IngestStore and rolls back when the block raises."""

    def __init__(self) -> None:
        self.members: dict[tuple[str, str], SourceMember] = {}
        self.golden_of: dict[tuple[str, str], int | None] = {}
        self.goldens: dict[int, GoldenFields | None] = {}
        self.runs: list[RunRecord] = []
        self.candidates: set[tuple[str, str, str, str]] = set()
        self._last_id = 0
        self.fail_on_record_run = False
        self.deadlines: dict[tuple[str, str, str], GapDeadline] = {}

    @asynccontextmanager
    async def __call__(self) -> AsyncIterator[InMemoryBackend]:
        saved = copy.deepcopy(self.__dict__)
        try:
            yield self
        except BaseException:
            self.__dict__.update(saved)
            raise

    async def lock_tenant(self, tenant: str) -> None:
        return None

    async def has_page(self, tenant: str, content_hash: str) -> bool:
        return any(run.content_hash == content_hash for run in self.runs)

    async def upsert_member(self, tenant: str, member: SourceMember) -> UpsertOutcome:
        key = (tenant, member.member_key)
        stored = self.members.get(key)
        if stored is not None and stored.snapshot_date > member.snapshot_date:
            return "unchanged"
        if stored == member:
            return "unchanged"
        self.members[key] = member
        self.golden_of.setdefault(key, None)
        return "updated" if stored is not None else "inserted"

    async def golden_id_of(self, tenant: str, member_key: str) -> int | None:
        return self.golden_of.get((tenant, member_key))

    async def neighbours(self, tenant: str, member: SourceMember) -> list[Neighbour]:
        return [
            Neighbour(other, self.golden_of[(t, other.member_key)])
            for (t, _key), other in self.members.items()
            if t == tenant
            and other.member_key != member.member_key
            and other.last_name.casefold() == member.last_name.casefold()
            and other.birth_year == member.birth_year
        ]

    async def add_review_candidate(
        self, tenant: str, first_key: str, second_key: str, reason: str
    ) -> None:
        self.candidates.add((tenant, first_key, second_key, reason))

    async def create_golden(self, tenant: str) -> int:
        self._last_id += 1
        golden_id = self._last_id
        self.goldens[golden_id] = None
        return golden_id

    async def assign_golden(
        self, tenant: str, member_key: str, target: int, absorbed: Sequence[int]
    ) -> None:
        for key, current in list(self.golden_of.items()):
            if key == (tenant, member_key) or current in absorbed:
                self.golden_of[key] = target
        for golden_id in absorbed:
            self.goldens.pop(golden_id, None)

    async def members_of(self, golden_id: int) -> list[SourceMember]:
        return [self.members[k] for k, g in self.golden_of.items() if g == golden_id]

    async def save_golden(self, golden_id: int, golden: GoldenFields) -> None:
        self.goldens[golden_id] = golden

    async def record_run(self, tenant: str, run: RunRecord) -> int:
        if self.fail_on_record_run:
            message = "the database went away"
            raise RuntimeError(message)
        self.runs.append(run)
        return len(self.runs)

    async def upsert_deadlines(
        self, tenant: str, deadlines: Sequence[GapDeadline]
    ) -> DeadlineCounts:
        counts = {"inserted": 0, "updated": 0, "unchanged": 0}
        for item in deadlines:
            key = (tenant, item.member_key, item.measure)
            stored = self.deadlines.get(key)
            outcome = (
                "inserted" if stored is None else ("unchanged" if stored == item else "updated")
            )
            counts[outcome] += 1
            self.deadlines[key] = item
        known = {key for (t, key) in self.members if t == tenant}
        unknown = {d.member_key for d in deadlines} - known
        return DeadlineCounts(
            counts["inserted"], counts["updated"], counts["unchanged"], len(unknown)
        )


def golden_count(backend: InMemoryBackend) -> int:
    return len(backend.goldens)


def stored_keys(backend: InMemoryBackend) -> list[Any]:
    return sorted(key for _tenant, key in backend.members)
