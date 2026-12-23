"""Add the table of gap deadlines.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-23 17:53:39.480321
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply the revision."""
    op.create_table(
        "gap_deadline",
        sa.Column("tenant", sa.Text(), nullable=False),
        sa.Column("member_key", sa.Text(), nullable=False),
        sa.Column("measure", sa.Text(), nullable=False),
        sa.Column("close_by", sa.Date(), nullable=False),
        sa.PrimaryKeyConstraint("tenant", "member_key", "measure", name=op.f("pk_gap_deadline")),
    )


def downgrade() -> None:
    """Revert the revision."""
    op.drop_table("gap_deadline")
