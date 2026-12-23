"""Create the member, golden record and ingest tables.

Revision ID: 0001
Revises:
Create Date: 2026-12-23 15:50:54.353405
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply the revision."""
    op.create_table(
        "golden_record",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("tenant", sa.Text(), nullable=False),
        sa.Column("first_name", sa.Text(), server_default="", nullable=False),
        sa.Column("last_name", sa.Text(), server_default="", nullable=False),
        sa.Column("sex", sa.Text(), nullable=True),
        sa.Column("birth_year", sa.Integer(), nullable=True),
        sa.Column("preferred_language", sa.Text(), nullable=True),
        sa.Column("phone", sa.Text(), nullable=True),
        sa.Column("care_manager", sa.Text(), nullable=True),
        sa.Column("risk_level", sa.Text(), nullable=True),
        sa.Column(
            "open_gaps", postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False
        ),
        sa.Column("last_contact_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_contact_outcome", sa.Text(), nullable=True),
        sa.Column("opt_out", sa.Text(), server_default="unknown", nullable=False),
        sa.Column("deceased_date", sa.Date(), nullable=True),
        sa.Column("do_not_contact", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("consent_unknown", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "conflicts", postgresql.ARRAY(sa.Text()), server_default=sa.text("'{}'"), nullable=False
        ),
        sa.Column("member_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_golden_record")),
    )
    op.create_index(
        "ix_golden_record_care_manager",
        "golden_record",
        ["tenant", "care_manager"],
        unique=False,
        postgresql_where=sa.text("NOT do_not_contact"),
    )
    op.create_table(
        "ingest_run",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("tenant", sa.Text(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=True),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("content_hash", sa.Text(), nullable=False),
        sa.Column("replay", sa.Boolean(), nullable=False),
        sa.Column("received", sa.Integer(), nullable=False),
        sa.Column("inserted", sa.Integer(), nullable=False),
        sa.Column("updated", sa.Integer(), nullable=False),
        sa.Column("unchanged", sa.Integer(), nullable=False),
        sa.Column("flagged", sa.Integer(), nullable=False),
        sa.Column("rejected", sa.Integer(), nullable=False),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ingest_run")),
    )
    op.create_index(
        "ix_ingest_run_tenant_content_hash", "ingest_run", ["tenant", "content_hash"], unique=False
    )
    op.create_index("ix_ingest_run_tenant_id", "ingest_run", ["tenant", "id"], unique=False)
    op.create_table(
        "review_candidate",
        sa.Column("tenant", sa.Text(), nullable=False),
        sa.Column("member_key_a", sa.Text(), nullable=False),
        sa.Column("member_key_b", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint(
            "tenant", "member_key_a", "member_key_b", name=op.f("pk_review_candidate")
        ),
    )
    op.create_table(
        "rejected_row",
        sa.Column("run_id", sa.BigInteger(), nullable=False),
        sa.Column("row_index", sa.Integer(), nullable=False),
        sa.Column("tenant", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["run_id"], ["ingest_run.id"], name=op.f("fk_rejected_row_run_id_ingest_run")
        ),
        sa.PrimaryKeyConstraint("run_id", "row_index", name=op.f("pk_rejected_row")),
    )
    op.create_table(
        "row_flag",
        sa.Column("run_id", sa.BigInteger(), nullable=False),
        sa.Column("member_key", sa.Text(), nullable=False),
        sa.Column("flag", sa.Text(), nullable=False),
        sa.Column("tenant", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["run_id"], ["ingest_run.id"], name=op.f("fk_row_flag_run_id_ingest_run")
        ),
        sa.PrimaryKeyConstraint("run_id", "member_key", "flag", name=op.f("pk_row_flag")),
    )
    op.create_table(
        "source_member",
        sa.Column("tenant", sa.Text(), nullable=False),
        sa.Column("member_key", sa.Text(), nullable=False),
        sa.Column("golden_id", sa.BigInteger(), nullable=True),
        sa.Column("first_name", sa.Text(), nullable=False),
        sa.Column("last_name", sa.Text(), nullable=False),
        sa.Column(
            "last_name_key",
            sa.Text(),
            sa.Computed("lower(last_name)", persisted=True),
            nullable=False,
        ),
        sa.Column("sex", sa.Text(), nullable=True),
        sa.Column("birth_year", sa.Integer(), nullable=True),
        sa.Column("preferred_language", sa.Text(), nullable=True),
        sa.Column("phone", sa.Text(), nullable=True),
        sa.Column("care_manager", sa.Text(), nullable=True),
        sa.Column("risk_level", sa.Text(), nullable=True),
        sa.Column("open_gaps", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("last_contact_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_contact_outcome", sa.Text(), nullable=True),
        sa.Column("opt_out", sa.Text(), nullable=False),
        sa.Column("deceased", sa.Boolean(), nullable=False),
        sa.Column("deceased_date", sa.Date(), nullable=True),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("flags", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["golden_id"],
            ["golden_record.id"],
            name=op.f("fk_source_member_golden_id_golden_record"),
        ),
        sa.PrimaryKeyConstraint("tenant", "member_key", name=op.f("pk_source_member")),
    )
    op.create_index("ix_source_member_golden_id", "source_member", ["golden_id"], unique=False)
    op.create_index(
        "ix_source_member_match",
        "source_member",
        ["tenant", "last_name_key", "birth_year"],
        unique=False,
    )


def downgrade() -> None:
    """Revert the revision."""
    op.drop_index("ix_source_member_match", table_name="source_member")
    op.drop_index("ix_source_member_golden_id", table_name="source_member")
    op.drop_table("source_member")
    op.drop_table("row_flag")
    op.drop_table("rejected_row")
    op.drop_table("review_candidate")
    op.drop_index("ix_ingest_run_tenant_id", table_name="ingest_run")
    op.drop_index("ix_ingest_run_tenant_content_hash", table_name="ingest_run")
    op.drop_table("ingest_run")
    op.drop_index(
        "ix_golden_record_care_manager",
        table_name="golden_record",
        postgresql_where=sa.text("NOT do_not_contact"),
    )
    op.drop_table("golden_record")
