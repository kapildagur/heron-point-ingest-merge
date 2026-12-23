"""The schema, described once as typed SQLAlchemy models. Alembic reads this metadata."""

from __future__ import annotations

import datetime as dt
from typing import cast

from sqlalchemy import (
    BigInteger,
    Boolean,
    Computed,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    MetaData,
    Table,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

__all__ = [
    "Base",
    "gap_deadline",
    "golden_record",
    "ingest_run",
    "rejected_row",
    "review_candidate",
    "row_flag",
    "source_member",
]

# Named constraints let Alembic drop and compare them reliably.
_NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base of the models; its metadata carries the naming convention."""

    metadata = MetaData(naming_convention=_NAMING)


class GoldenRecordRow(Base):
    """The merged record of one person."""

    __tablename__ = "golden_record"
    __table_args__ = (
        Index(
            "ix_golden_record_care_manager",
            "tenant",
            "care_manager",
            postgresql_where=text("NOT do_not_contact"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    tenant: Mapped[str] = mapped_column(Text)
    first_name: Mapped[str] = mapped_column(Text, server_default="")
    last_name: Mapped[str] = mapped_column(Text, server_default="")
    sex: Mapped[str | None] = mapped_column(Text)
    birth_year: Mapped[int | None] = mapped_column(Integer)
    preferred_language: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(Text)
    care_manager: Mapped[str | None] = mapped_column(Text)
    risk_level: Mapped[str | None] = mapped_column(Text)
    open_gaps: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'"))
    last_contact_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    last_contact_outcome: Mapped[str | None] = mapped_column(Text)
    opt_out: Mapped[str] = mapped_column(Text, server_default="unknown")
    deceased_date: Mapped[dt.date | None] = mapped_column(Date)
    do_not_contact: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    consent_unknown: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    conflicts: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'"))
    member_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class SourceMemberRow(Base):
    """One row of an export, identified by tenant and source member key."""

    __tablename__ = "source_member"
    __table_args__ = (
        Index("ix_source_member_match", "tenant", "last_name_key", "birth_year"),
        Index("ix_source_member_golden_id", "golden_id"),
    )

    tenant: Mapped[str] = mapped_column(Text, primary_key=True)
    member_key: Mapped[str] = mapped_column(Text, primary_key=True)
    golden_id: Mapped[int | None] = mapped_column(ForeignKey("golden_record.id"))
    first_name: Mapped[str] = mapped_column(Text)
    last_name: Mapped[str] = mapped_column(Text)
    # Computed by the database, so matching compares lower-cased names the same way everywhere.
    last_name_key: Mapped[str] = mapped_column(Text, Computed("lower(last_name)", persisted=True))
    sex: Mapped[str | None] = mapped_column(Text)
    birth_year: Mapped[int | None] = mapped_column(Integer)
    preferred_language: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(Text)
    care_manager: Mapped[str | None] = mapped_column(Text)
    risk_level: Mapped[str | None] = mapped_column(Text)
    open_gaps: Mapped[list[str]] = mapped_column(ARRAY(Text))
    last_contact_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    last_contact_outcome: Mapped[str | None] = mapped_column(Text)
    opt_out: Mapped[str] = mapped_column(Text)
    deceased: Mapped[bool] = mapped_column(Boolean)
    deceased_date: Mapped[dt.date | None] = mapped_column(Date)
    snapshot_date: Mapped[dt.date] = mapped_column(Date)
    flags: Mapped[list[str]] = mapped_column(ARRAY(Text))
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class IngestRunRow(Base):
    """The record of one page ingest."""

    __tablename__ = "ingest_run"
    __table_args__ = (
        Index("ix_ingest_run_tenant_id", "tenant", "id"),
        Index("ix_ingest_run_tenant_content_hash", "tenant", "content_hash"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    tenant: Mapped[str] = mapped_column(Text)
    page: Mapped[int | None] = mapped_column(Integer)
    snapshot_date: Mapped[dt.date] = mapped_column(Date)
    content_hash: Mapped[str] = mapped_column(Text)
    replay: Mapped[bool] = mapped_column(Boolean)
    received: Mapped[int] = mapped_column(Integer)
    inserted: Mapped[int] = mapped_column(Integer)
    updated: Mapped[int] = mapped_column(Integer)
    unchanged: Mapped[int] = mapped_column(Integer)
    flagged: Mapped[int] = mapped_column(Integer)
    rejected: Mapped[int] = mapped_column(Integer)
    started_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class RowFlagRow(Base):
    """A data quality flag raised on one member in one run."""

    __tablename__ = "row_flag"

    run_id: Mapped[int] = mapped_column(ForeignKey("ingest_run.id"), primary_key=True)
    member_key: Mapped[str] = mapped_column(Text, primary_key=True)
    flag: Mapped[str] = mapped_column(Text, primary_key=True)
    tenant: Mapped[str] = mapped_column(Text)


class RejectedRowRow(Base):
    """A row that could not be kept, with the reason and no member data."""

    __tablename__ = "rejected_row"

    run_id: Mapped[int] = mapped_column(ForeignKey("ingest_run.id"), primary_key=True)
    row_index: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text)


class ReviewCandidateRow(Base):
    """A pair of members that nearly match and wait for a person."""

    __tablename__ = "review_candidate"

    tenant: Mapped[str] = mapped_column(Text, primary_key=True)
    member_key_a: Mapped[str] = mapped_column(Text, primary_key=True)
    member_key_b: Mapped[str] = mapped_column(Text, primary_key=True)
    reason: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class GapDeadlineRow(Base):
    """The date by which a member's gap on one measure should be closed."""

    __tablename__ = "gap_deadline"

    tenant: Mapped[str] = mapped_column(Text, primary_key=True)
    member_key: Mapped[str] = mapped_column(Text, primary_key=True)
    measure: Mapped[str] = mapped_column(Text, primary_key=True)
    close_by: Mapped[dt.date] = mapped_column(Date)


# Statements are built on the tables. The ORM identity map and lazy loading are not used.
golden_record = cast("Table", GoldenRecordRow.__table__)
source_member = cast("Table", SourceMemberRow.__table__)
ingest_run = cast("Table", IngestRunRow.__table__)
row_flag = cast("Table", RowFlagRow.__table__)
rejected_row = cast("Table", RejectedRowRow.__table__)
review_candidate = cast("Table", ReviewCandidateRow.__table__)
gap_deadline = cast("Table", GapDeadlineRow.__table__)
