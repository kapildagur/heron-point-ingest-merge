"""The ingest use case: store a page, link duplicates and refresh the merged records."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ingest_merge.domain.matching import MatchKind, candidate_reason, match_kind
from ingest_merge.domain.merge import build_golden
from ingest_merge.domain.models import Reject, RunRecord, RunSummary, SourceMember
from ingest_merge.domain.normalise import parse_member

if TYPE_CHECKING:
    from ingest_merge.domain.nicknames import NicknameDirectory
    from ingest_merge.domain.page import Page
    from ingest_merge.domain.ports import IngestStore, UnitOfWork

__all__ = ["IngestService"]


class IngestService:
    """Ingests export pages idempotently: a replayed page changes nothing."""

    def __init__(self, unit_of_work: UnitOfWork, names: NicknameDirectory) -> None:
        """Use `unit_of_work` for one transaction per page, and `names` to match first names."""
        self._unit_of_work = unit_of_work
        self._names = names

    async def ingest_page(self, tenant: str, page: Page) -> RunSummary:
        """Store the page for the tenant and return the counts of the run."""
        parsed = [parse_member(row, page.snapshot_date) for row in page.rows]
        members = [p for p in parsed if isinstance(p, SourceMember)]
        rejects = tuple((i, p.reason) for i, p in enumerate(parsed) if isinstance(p, Reject))
        counts = {"inserted": 0, "updated": 0, "unchanged": 0}
        async with self._unit_of_work() as store:
            # One ingest per tenant at a time, so concurrent copies of a page cannot interleave.
            await store.lock_tenant(tenant)
            replay = await store.has_page(tenant, page.content_hash)
            touched: set[int] = set()
            for member in members:
                outcome = await store.upsert_member(tenant, member)
                counts[outcome] += 1
                if outcome != "unchanged":
                    touched.add(await self._link(store, tenant, member))
            for golden_id in sorted(touched):
                await store.save_golden(golden_id, build_golden(await store.members_of(golden_id)))
            flags = tuple((m.member_key, flag) for m in members for flag in m.flags)
            run_id = await store.record_run(
                tenant,
                RunRecord(
                    page=page.page,
                    snapshot_date=page.snapshot_date,
                    content_hash=page.content_hash,
                    replay=replay,
                    received=len(page.rows),
                    inserted=counts["inserted"],
                    updated=counts["updated"],
                    unchanged=counts["unchanged"],
                    flags=flags,
                    rejects=rejects,
                ),
            )
        return RunSummary(
            run_id=run_id,
            replay=replay,
            received=len(page.rows),
            inserted=counts["inserted"],
            updated=counts["updated"],
            unchanged=counts["unchanged"],
            flagged=sum(1 for m in members if m.flags),
            rejected=len(rejects),
        )

    async def _link(self, store: IngestStore, tenant: str, member: SourceMember) -> int:
        """Attach the member to a golden record, absorbing records it matches automatically."""
        own = await store.golden_id_of(tenant, member.member_key)
        golden_ids: set[int] = {own} if own is not None else set()
        for neighbour in await store.neighbours(tenant, member):
            kind = match_kind(member, neighbour.member, self._names)
            if kind is MatchKind.AUTO and neighbour.golden_id is not None:
                golden_ids.add(neighbour.golden_id)
            elif kind is MatchKind.CANDIDATE:
                first, second = sorted((member.member_key, neighbour.member.member_key))
                reason = candidate_reason(member, neighbour.member)
                await store.add_review_candidate(tenant, first, second, reason)
        target = min(golden_ids) if golden_ids else await store.create_golden(tenant)
        await store.assign_golden(tenant, member.member_key, target, sorted(golden_ids - {target}))
        return target
