"""SQLAlchemy adapters of the storage ports."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    RowMapping,
    and_,
    delete,
    func,
    literal_column,
    or_,
    select,
    tuple_,
    update,
)
from sqlalchemy.dialects.postgresql import aggregate_order_by, insert

from ingest_merge.db.models import (
    gap_deadline,
    golden_record,
    ingest_run,
    rejected_row,
    review_candidate,
    row_flag,
    source_member,
)
from ingest_merge.domain.models import (
    DeadlineCounts,
    GoldenFields,
    GoldenView,
    Neighbour,
    OptOut,
    SourceMember,
    StatusReport,
)

if TYPE_CHECKING:
    import datetime as dt
    from collections.abc import AsyncIterator, Sequence

    from sqlalchemy import ColumnElement, ScalarSelect, Select, Table
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
    from sqlalchemy.sql.dml import ReturningInsert

    from ingest_merge.domain.models import GapDeadline, RunRecord, UpsertOutcome

__all__ = ["SqlAlchemyIngestStore", "SqlAlchemyMemberReader", "SqlAlchemyUnitOfWork"]

_DATA_COLUMNS = (
    "first_name", "last_name", "sex", "birth_year", "preferred_language", "phone",
    "care_manager", "risk_level", "open_gaps", "last_contact_at", "last_contact_outcome",
    "opt_out", "deceased", "deceased_date", "snapshot_date", "flags",
)  # fmt: skip
_RECENT_RUNS = 20
_RECENT_ROWS = 50


def _member_values(tenant: str, m: SourceMember) -> dict[str, Any]:
    return {
        "tenant": tenant,
        "member_key": m.member_key,
        "first_name": m.first_name,
        "last_name": m.last_name,
        "sex": m.sex,
        "birth_year": m.birth_year,
        "preferred_language": m.preferred_language,
        "phone": m.phone,
        "care_manager": m.care_manager,
        "risk_level": m.risk_level,
        "open_gaps": list(m.open_gaps),
        "last_contact_at": m.last_contact_at,
        "last_contact_outcome": m.last_contact_outcome,
        "opt_out": m.opt_out.value,
        "deceased": m.deceased,
        "deceased_date": m.deceased_date,
        "snapshot_date": m.snapshot_date,
        "flags": list(m.flags),
    }


def _to_member(row: RowMapping) -> SourceMember:
    return SourceMember(
        member_key=row["member_key"],
        first_name=row["first_name"],
        last_name=row["last_name"],
        sex=row["sex"],
        birth_year=row["birth_year"],
        preferred_language=row["preferred_language"],
        phone=row["phone"],
        care_manager=row["care_manager"],
        risk_level=row["risk_level"],
        open_gaps=tuple(row["open_gaps"]),
        last_contact_at=row["last_contact_at"],
        last_contact_outcome=row["last_contact_outcome"],
        opt_out=OptOut(row["opt_out"]),
        deceased=row["deceased"],
        deceased_date=row["deceased_date"],
        snapshot_date=row["snapshot_date"],
        flags=tuple(row["flags"]),
    )


def _golden_values(g: GoldenFields) -> dict[str, Any]:
    return {
        "first_name": g.first_name,
        "last_name": g.last_name,
        "sex": g.sex,
        "birth_year": g.birth_year,
        "preferred_language": g.preferred_language,
        "phone": g.phone,
        "care_manager": g.care_manager,
        "risk_level": g.risk_level,
        "open_gaps": list(g.open_gaps),
        "last_contact_at": g.last_contact_at,
        "last_contact_outcome": g.last_contact_outcome,
        "opt_out": g.opt_out.value,
        "deceased_date": g.deceased_date,
        "do_not_contact": g.do_not_contact,
        "consent_unknown": g.consent_unknown,
        "conflicts": list(g.conflicts),
        "member_count": g.member_count,
    }


def _to_view(row: RowMapping) -> GoldenView:
    fields = GoldenFields(
        first_name=row["first_name"],
        last_name=row["last_name"],
        sex=row["sex"],
        birth_year=row["birth_year"],
        preferred_language=row["preferred_language"],
        phone=row["phone"],
        care_manager=row["care_manager"],
        risk_level=row["risk_level"],
        open_gaps=tuple(row["open_gaps"]),
        last_contact_at=row["last_contact_at"],
        last_contact_outcome=row["last_contact_outcome"],
        opt_out=OptOut(row["opt_out"]),
        deceased_date=row["deceased_date"],
        do_not_contact=row["do_not_contact"],
        consent_unknown=row["consent_unknown"],
        conflicts=tuple(row["conflicts"]),
        member_count=row["member_count"],
    )
    return GoldenView(row["id"], fields, tuple(row["member_keys"]))


def _golden_with_keys() -> Select[Any]:
    """Select golden records with the sorted source keys merged into each."""
    member_keys = func.array_agg(
        aggregate_order_by(source_member.c.member_key, source_member.c.member_key)
    ).label("member_keys")
    return (
        select(golden_record, member_keys)
        .join(source_member, source_member.c.golden_id == golden_record.c.id)
        .group_by(golden_record.c.id)
    )


class SqlAlchemyIngestStore:
    """The storage operations of one ingest transaction, on one session."""

    def __init__(self, session: AsyncSession) -> None:
        """Use `session`, whose transaction the unit of work controls."""
        self._session = session

    async def lock_tenant(self, tenant: str) -> None:
        """Hold a transaction-scoped advisory lock for the tenant."""
        await self._session.execute(select(func.pg_advisory_xact_lock(func.hashtext(tenant))))

    async def has_page(self, tenant: str, content_hash: str) -> bool:
        """Return True when a run with the same content hash exists."""
        query = (
            select(ingest_run.c.id)
            .where(ingest_run.c.tenant == tenant, ingest_run.c.content_hash == content_hash)
            .limit(1)
        )
        return (await self._session.execute(query)).first() is not None

    async def upsert_member(self, tenant: str, member: SourceMember) -> UpsertOutcome:
        """Insert or update the member unless a newer snapshot is stored."""
        insertion = insert(source_member).values(_member_values(tenant, member))
        excluded = insertion.excluded
        statement: ReturningInsert[Any] = insertion.on_conflict_do_update(
            index_elements=[source_member.c.tenant, source_member.c.member_key],
            set_={
                **{name: excluded[name] for name in _DATA_COLUMNS},
                "updated_at": func.now(),
            },
            where=and_(
                source_member.c.snapshot_date <= excluded.snapshot_date,
                tuple_(*[source_member.c[name] for name in _DATA_COLUMNS]).is_distinct_from(
                    tuple_(*[excluded[name] for name in _DATA_COLUMNS])
                ),
            ),
        ).returning(literal_column("(xmax = 0)").label("inserted"))
        row = (await self._session.execute(statement)).first()
        if row is None:
            return "unchanged"
        return "inserted" if row.inserted else "updated"

    async def golden_id_of(self, tenant: str, member_key: str) -> int | None:
        """Return the golden record id of the member, or None."""
        query = select(source_member.c.golden_id).where(
            source_member.c.tenant == tenant, source_member.c.member_key == member_key
        )
        return (await self._session.execute(query)).scalar_one_or_none()

    async def neighbours(self, tenant: str, member: SourceMember) -> list[Neighbour]:
        """Return stored members with the same last name and birth year."""
        if not member.last_name or member.birth_year is None:
            return []
        query = select(source_member).where(
            source_member.c.tenant == tenant,
            source_member.c.last_name_key == func.lower(member.last_name),
            source_member.c.birth_year == member.birth_year,
            source_member.c.member_key != member.member_key,
        )
        rows = (await self._session.execute(query)).mappings().all()
        return [Neighbour(_to_member(r), r["golden_id"]) for r in rows]

    async def add_review_candidate(
        self, tenant: str, first_key: str, second_key: str, reason: str
    ) -> None:
        """Record a near match once."""
        statement = (
            insert(review_candidate)
            .values(tenant=tenant, member_key_a=first_key, member_key_b=second_key, reason=reason)
            .on_conflict_do_nothing()
        )
        await self._session.execute(statement)

    async def create_golden(self, tenant: str) -> int:
        """Insert an empty golden record and return its id."""
        statement = insert(golden_record).values(tenant=tenant).returning(golden_record.c.id)
        return int((await self._session.execute(statement)).scalar_one())

    async def assign_golden(
        self, tenant: str, member_key: str, target: int, absorbed: Sequence[int]
    ) -> None:
        """Link the member and every member of the absorbed records to the target."""
        await self._session.execute(
            update(source_member)
            .where(
                source_member.c.tenant == tenant,
                or_(
                    source_member.c.member_key == member_key,
                    source_member.c.golden_id.in_(list(absorbed)),
                ),
            )
            .values(golden_id=target)
        )
        if absorbed:
            await self._session.execute(
                delete(golden_record).where(golden_record.c.id.in_(list(absorbed)))
            )

    async def members_of(self, golden_id: int) -> list[SourceMember]:
        """Return the members linked to the golden record."""
        query = select(source_member).where(source_member.c.golden_id == golden_id)
        return [_to_member(r) for r in (await self._session.execute(query)).mappings().all()]

    async def save_golden(self, golden_id: int, golden: GoldenFields) -> None:
        """Store the merged fields."""
        await self._session.execute(
            update(golden_record)
            .where(golden_record.c.id == golden_id)
            .values(**_golden_values(golden), updated_at=func.now())
        )

    async def record_run(self, tenant: str, run: RunRecord) -> int:
        """Store the run with its flags and rejects, and return the run id."""
        statement = (
            insert(ingest_run)
            .values(
                tenant=tenant,
                page=run.page,
                snapshot_date=run.snapshot_date,
                content_hash=run.content_hash,
                replay=run.replay,
                received=run.received,
                inserted=run.inserted,
                updated=run.updated,
                unchanged=run.unchanged,
                flagged=len({key for key, _ in run.flags}),
                rejected=len(run.rejects),
            )
            .returning(ingest_run.c.id)
        )
        run_id = int((await self._session.execute(statement)).scalar_one())
        if run.flags:
            await self._session.execute(
                insert(row_flag),
                [
                    {"run_id": run_id, "tenant": tenant, "member_key": key, "flag": flag}
                    for key, flag in run.flags
                ],
            )
        if run.rejects:
            await self._session.execute(
                insert(rejected_row),
                [
                    {"run_id": run_id, "tenant": tenant, "row_index": index, "reason": reason}
                    for index, reason in run.rejects
                ],
            )
        return run_id

    async def upsert_deadlines(
        self, tenant: str, deadlines: Sequence[GapDeadline]
    ) -> DeadlineCounts:
        """Store the deadlines, replace a changed date, and count members not stored yet."""
        counts = {"inserted": 0, "updated": 0, "unchanged": 0}
        for item in deadlines:
            insertion = insert(gap_deadline).values(
                tenant=tenant, member_key=item.member_key, measure=item.measure,
                close_by=item.close_by,
            )  # fmt: skip
            statement: ReturningInsert[Any] = insertion.on_conflict_do_update(
                index_elements=[
                    gap_deadline.c.tenant,
                    gap_deadline.c.member_key,
                    gap_deadline.c.measure,
                ],
                set_={"close_by": insertion.excluded.close_by},
                where=gap_deadline.c.close_by.is_distinct_from(insertion.excluded.close_by),
            ).returning(literal_column("(xmax = 0)").label("inserted"))
            row = (await self._session.execute(statement)).first()
            counts["unchanged" if row is None else ("inserted" if row.inserted else "updated")] += 1
        keys = {item.member_key for item in deadlines}
        known = set()
        if keys:
            found = await self._session.execute(
                select(source_member.c.member_key).where(
                    source_member.c.tenant == tenant, source_member.c.member_key.in_(keys)
                )
            )
            known = {row[0] for row in found}
        return DeadlineCounts(
            counts["inserted"], counts["updated"], counts["unchanged"], len(keys - known)
        )


class SqlAlchemyUnitOfWork:
    """Opens one session and one transaction per ingest."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        """Open sessions from `sessions`."""
        self._sessions = sessions

    @asynccontextmanager
    async def __call__(self) -> AsyncIterator[SqlAlchemyIngestStore]:
        """Yield a store; commit when the block ends, roll back when it raises."""
        async with self._sessions.begin() as session:
            yield SqlAlchemyIngestStore(session)


class SqlAlchemyMemberReader:
    """Read-only queries, each on its own short session."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        """Open sessions from `sessions`."""
        self._sessions = sessions

    async def _views(self, query: Select[Any]) -> list[GoldenView]:
        async with self._sessions() as session:
            rows = (await session.execute(query)).mappings().all()
        return [_to_view(r) for r in rows]

    async def lookup(self, tenant: str, member_key: str) -> GoldenView | None:
        """Return the golden record that contains the member."""
        owner = (
            select(source_member.c.golden_id)
            .where(source_member.c.tenant == tenant, source_member.c.member_key == member_key)
            .scalar_subquery()
        )
        views = await self._views(
            _golden_with_keys().where(golden_record.c.tenant == tenant, golden_record.c.id == owner)
        )
        return views[0] if views else None

    async def by_care_manager(
        self, tenant: str, care_manager: str, limit: int, offset: int
    ) -> list[GoldenView]:
        """Return one page of the care manager's records in id order."""
        return await self._views(
            _golden_with_keys()
            .where(golden_record.c.tenant == tenant, golden_record.c.care_manager == care_manager)
            .order_by(golden_record.c.id)
            .limit(limit)
            .offset(offset)
        )

    async def contactable(self, tenant: str, care_manager: str) -> list[GoldenView]:
        """Return the care manager's records that are not do-not-contact."""
        return await self._views(
            _golden_with_keys().where(
                golden_record.c.tenant == tenant,
                golden_record.c.care_manager == care_manager,
                golden_record.c.do_not_contact.is_(False),
            )
        )

    async def deadlines_for(
        self, tenant: str, golden_ids: Sequence[int]
    ) -> dict[int, dict[str, dt.date]]:
        """Return, per golden record and measure, the earliest deadline among its members."""
        if not golden_ids:
            return {}
        query = (
            select(
                source_member.c.golden_id,
                gap_deadline.c.measure,
                func.min(gap_deadline.c.close_by).label("close_by"),
            )
            .join(
                gap_deadline,
                and_(
                    gap_deadline.c.tenant == source_member.c.tenant,
                    gap_deadline.c.member_key == source_member.c.member_key,
                ),
            )
            .where(
                source_member.c.tenant == tenant, source_member.c.golden_id.in_(list(golden_ids))
            )
            .group_by(source_member.c.golden_id, gap_deadline.c.measure)
        )
        async with self._sessions() as session:
            rows = (await session.execute(query)).all()
        result: dict[int, dict[str, dt.date]] = {}
        for golden_id, measure, close_by in rows:
            result.setdefault(golden_id, {})[measure] = close_by
        return result

    async def status(self, tenant: str) -> StatusReport:
        """Return counts, recent runs, flag totals, rejects and review candidates."""

        def count(table: Table, *extra: ColumnElement[bool]) -> ScalarSelect[int]:
            query = select(func.count()).select_from(table).where(table.c.tenant == tenant, *extra)
            return query.scalar_subquery()

        counts_query = select(
            count(source_member).label("source_members"),
            count(golden_record).label("golden_records"),
            count(golden_record, golden_record.c.do_not_contact.is_(True)).label("do_not_contact"),
            count(golden_record, golden_record.c.consent_unknown.is_(True)).label(
                "consent_unknown"
            ),
            count(review_candidate).label("review_candidates"),
        )
        runs_query = (
            select(
                *(
                    ingest_run.c[name]
                    for name in (
                        "id",
                        "page",
                        "snapshot_date",
                        "replay",
                        "received",
                        "inserted",
                        "updated",
                        "unchanged",
                        "flagged",
                        "rejected",
                        "started_at",
                    )
                )
            )
            .where(ingest_run.c.tenant == tenant)
            .order_by(ingest_run.c.id.desc())
            .limit(_RECENT_RUNS)
        )
        # Counted from the stored members, so a replayed page does not count its flags twice.
        flag_names = (
            select(func.unnest(source_member.c.flags).label("flag"))
            .where(source_member.c.tenant == tenant)
            .subquery()
        )
        flag_total = func.count().label("members")
        flags_query = (
            select(flag_names.c.flag, flag_total)
            .group_by(flag_names.c.flag)
            .order_by(flag_total.desc(), flag_names.c.flag)
        )
        rejects_query = (
            select(rejected_row.c.run_id, rejected_row.c.row_index, rejected_row.c.reason)
            .where(rejected_row.c.tenant == tenant)
            .order_by(rejected_row.c.run_id.desc(), rejected_row.c.row_index)
            .limit(_RECENT_ROWS)
        )
        candidates_query = (
            select(
                review_candidate.c.member_key_a,
                review_candidate.c.member_key_b,
                review_candidate.c.reason,
            )
            .where(review_candidate.c.tenant == tenant)
            .order_by(review_candidate.c.created_at.desc())
            .limit(_RECENT_ROWS)
        )
        async with self._sessions() as session:
            counts = (await session.execute(counts_query)).mappings().one()
            runs = (await session.execute(runs_query)).mappings().all()
            flags = (await session.execute(flags_query)).mappings().all()
            rejects = (await session.execute(rejects_query)).mappings().all()
            candidates = (await session.execute(candidates_query)).mappings().all()
        return StatusReport(
            counts={key: int(value) for key, value in counts.items()},
            runs=[dict(r) for r in runs],
            flags=[dict(r) for r in flags],
            rejects=[dict(r) for r in rejects],
            review_candidates=[dict(r) for r in candidates],
        )
