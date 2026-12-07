"""add ops_runs workflow tables and mock_ops_applied

Revision ID: 0007_ops_runs
Revises: 0006_proposal_decisions
Create Date: 2026-12-07 22:00:00
"""

from collections.abc import Sequence
from alembic import op
import sqlalchemy as sa


revision: str = "0007_ops_runs"
down_revision: str | None = "0006_proposal_decisions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ops_runs",
        sa.Column("run_id", sa.String(length=64), primary_key=True),
        sa.Column("kind", sa.String(length=32), nullable=False, server_default="event_plan"),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("request_json", sa.Text(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_id", sa.String(length=128), nullable=False),
        sa.Column("snapshot_id", sa.String(length=64), nullable=True),
        sa.Column("rewrite_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("context_json", sa.Text(), nullable=True),
        sa.Column("reward_table_json", sa.Text(), nullable=True),
        sa.Column("documents_json", sa.Text(), nullable=True),
        sa.Column("apply_result_json", sa.Text(), nullable=True),
        sa.Column("created_at_utc", sa.String(length=40), nullable=False),
        sa.Column("updated_at_utc", sa.String(length=40), nullable=False),
    )
    op.create_index("ix_ops_runs_kind", "ops_runs", ["kind"])
    op.create_index("ix_ops_runs_status", "ops_runs", ["status"])

    op.create_table(
        "ops_run_steps",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "run_id",
            sa.String(length=64),
            sa.ForeignKey("ops_runs.run_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("step", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("started_at_utc", sa.String(length=40), nullable=False),
        sa.Column("ended_at_utc", sa.String(length=40), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "ai_ledger_id",
            sa.Integer(),
            sa.ForeignKey("ai_call_ledger.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("error_code", sa.String(length=64), nullable=True),
    )
    op.create_index("ix_ops_run_steps_run_id", "ops_run_steps", ["run_id"])

    op.create_table(
        "ops_drafts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "run_id",
            sa.String(length=64),
            sa.ForeignKey("ops_runs.run_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("author", sa.String(length=16), nullable=False),
        sa.Column("content_json", sa.Text(), nullable=False),
        sa.Column("violations_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("created_at_utc", sa.String(length=40), nullable=False),
        sa.UniqueConstraint("run_id", "version", name="uq_ops_drafts_run_version"),
    )
    op.create_index("ix_ops_drafts_run_id", "ops_drafts", ["run_id"])

    op.create_table(
        "ops_audit_log",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "run_id",
            sa.String(length=64),
            sa.ForeignKey("ops_runs.run_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("actor_label", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=32), nullable=False),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at_utc", sa.String(length=40), nullable=False),
    )
    op.create_index("ix_ops_audit_log_run_id", "ops_audit_log", ["run_id"])

    op.create_table(
        "mock_ops_applied",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column(
            "run_id",
            sa.String(length=64),
            sa.ForeignKey("ops_runs.run_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("config_json", sa.Text(), nullable=False),
        sa.Column("applied_at_utc", sa.String(length=40), nullable=False),
        sa.UniqueConstraint("idempotency_key", name="uq_mock_ops_applied_idempotency_key"),
    )
    op.create_index(
        "ix_mock_ops_applied_idempotency_key",
        "mock_ops_applied",
        ["idempotency_key"],
        unique=True,
    )
    op.create_index("ix_mock_ops_applied_run_id", "mock_ops_applied", ["run_id"])


def downgrade() -> None:
    op.drop_index("ix_mock_ops_applied_run_id", table_name="mock_ops_applied")
    op.drop_index("ix_mock_ops_applied_idempotency_key", table_name="mock_ops_applied")
    op.drop_table("mock_ops_applied")

    op.drop_index("ix_ops_audit_log_run_id", table_name="ops_audit_log")
    op.drop_table("ops_audit_log")

    op.drop_index("ix_ops_drafts_run_id", table_name="ops_drafts")
    op.drop_table("ops_drafts")

    op.drop_index("ix_ops_run_steps_run_id", table_name="ops_run_steps")
    op.drop_table("ops_run_steps")

    op.drop_index("ix_ops_runs_status", table_name="ops_runs")
    op.drop_index("ix_ops_runs_kind", table_name="ops_runs")
    op.drop_table("ops_runs")
