"""add proposal_decisions table

Revision ID: 0006_proposal_decisions
Revises: 0005_shared_ai_ledger_and_trends
Create Date: 2026-12-05 15:20:00
"""

from collections.abc import Sequence
from alembic import op
import sqlalchemy as sa


revision: str = "0006_proposal_decisions"
down_revision: str | None = "0005_shared_ai_ledger_and_trends"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "proposal_decisions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("snapshot_id", sa.String(length=64), nullable=False),
        sa.Column("proposal_id", sa.String(length=64), nullable=False),
        sa.Column("proposal_title", sa.String(length=200), nullable=False),
        sa.Column("decision", sa.String(length=32), nullable=False),
        sa.Column("reviewer_label", sa.String(length=64), nullable=False),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at_utc", sa.String(length=40), nullable=False),
    )
    op.create_index(
        "ix_proposal_decisions_snapshot_id",
        "proposal_decisions",
        ["snapshot_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_proposal_decisions_snapshot_id", table_name="proposal_decisions")
    op.drop_table("proposal_decisions")
