"""The use case that loads gap deadlines."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ingest_merge.domain.deadlines import parse_gap_deadlines
from ingest_merge.domain.models import DeadlineLoad

if TYPE_CHECKING:
    from ingest_merge.domain.ports import UnitOfWork

__all__ = ["DeadlineService"]


class DeadlineService:
    """Loads gap deadlines idempotently: a repeated file changes nothing."""

    def __init__(self, unit_of_work: UnitOfWork) -> None:
        """Use `unit_of_work` for one transaction per file."""
        self._unit_of_work = unit_of_work

    async def load(self, tenant: str, text: str) -> DeadlineLoad:
        """Store the readable rows of the CSV for the tenant and report the outcome."""
        parsed = parse_gap_deadlines(text)
        async with self._unit_of_work() as store:
            await store.lock_tenant(tenant)
            counts = await store.upsert_deadlines(tenant, parsed.rows)
        return DeadlineLoad(received=parsed.received, counts=counts, rejects=parsed.rejects)
