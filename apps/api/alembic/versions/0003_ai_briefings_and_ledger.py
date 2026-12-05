"""Add ai_call_ledger and ai_briefings tables

Revision ID: 0003_ai_briefings_and_ledger
Revises: 0002_cited_events
Create Date: 2026-12-05
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_ai_briefings_and_ledger"
down_revision: Union[str, None] = "0002_cited_events"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_call_ledger",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("called_at_utc", sa.String(length=40), nullable=False),
        sa.Column("utc_month", sa.String(length=7), nullable=False),
        sa.Column(
            "report_id",
            sa.String(length=64),
            sa.ForeignKey("review_reports.report_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("model", sa.String(length=64), nullable=False),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("reserved_usd", sa.Float(), nullable=False),
        sa.Column("reserved_krw", sa.Float(), nullable=False),
        sa.Column("actual_usd", sa.Float(), nullable=True),
        sa.Column("actual_krw", sa.Float(), nullable=True),
        sa.Column("usd_krw_rate", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
    )
    op.create_index("ix_ai_call_ledger_utc_month", "ai_call_ledger", ["utc_month"])
    op.create_index("ix_ai_call_ledger_report_id", "ai_call_ledger", ["report_id"])

    op.create_table(
        "ai_briefings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "report_id",
            sa.String(length=64),
            sa.ForeignKey("review_reports.report_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("model", sa.String(length=64), nullable=False),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("briefing_json", sa.Text(), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("estimated_usd", sa.Float(), nullable=False),
        sa.Column("estimated_krw", sa.Float(), nullable=False),
        sa.Column("usd_krw_rate", sa.Float(), nullable=False),
        sa.Column("created_at_utc", sa.String(length=40), nullable=False),
        sa.UniqueConstraint(
            "report_id",
            "model",
            "prompt_version",
            name="uq_ai_briefings_report_model_prompt",
        ),
    )
    op.create_index("ix_ai_briefings_report_id", "ai_briefings", ["report_id"])


def downgrade() -> None:
    op.drop_index("ix_ai_briefings_report_id", table_name="ai_briefings")
    op.drop_table("ai_briefings")
    op.drop_index("ix_ai_call_ledger_report_id", table_name="ai_call_ledger")
    op.drop_index("ix_ai_call_ledger_utc_month", table_name="ai_call_ledger")
    op.drop_table("ai_call_ledger")
