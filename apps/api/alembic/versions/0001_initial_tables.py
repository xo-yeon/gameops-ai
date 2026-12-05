"""Initial review_reports and triage_feedback tables

Revision ID: 0001_initial_tables
Revises:
Create Date: 2026-12-05
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_tables"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "review_reports",
        sa.Column("report_id", sa.String(length=64), primary_key=True),
        sa.Column("input_sha256", sa.String(length=64), nullable=False),
        sa.Column("engine_version", sa.String(length=64), nullable=False),
        sa.Column("input_source", sa.String(length=32), nullable=False),
        sa.Column("dataset_label", sa.String(length=160), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("anomaly_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("generated_at_utc", sa.String(length=40), nullable=False),
        sa.Column("report_json", sa.Text(), nullable=False),
    )
    op.create_index("ix_review_reports_input_sha256", "review_reports", ["input_sha256"])
    op.create_index("ix_review_reports_status", "review_reports", ["status"])

    op.create_table(
        "triage_feedback",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "report_id",
            sa.String(length=64),
            sa.ForeignKey("review_reports.report_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("candidate_id", sa.String(length=64), nullable=False),
        sa.Column("verdict", sa.String(length=32), nullable=False),
        sa.Column("reviewer_label", sa.String(length=64), nullable=False),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at_utc", sa.String(length=40), nullable=False),
    )
    op.create_index("ix_triage_feedback_report_id", "triage_feedback", ["report_id"])


def downgrade() -> None:
    op.drop_index("ix_triage_feedback_report_id", table_name="triage_feedback")
    op.drop_table("triage_feedback")
    op.drop_index("ix_review_reports_status", table_name="review_reports")
    op.drop_index("ix_review_reports_input_sha256", table_name="review_reports")
    op.drop_table("review_reports")
