"""share ai_call_ledger across features and add trend_briefings cache

Revision ID: 0005_shared_ai_ledger_and_trends
Revises: 0004_reward_review_verdicts
Create Date: 2026-12-05 15:00:00
"""

from collections.abc import Sequence
from alembic import op
import sqlalchemy as sa


revision: str = "0005_shared_ai_ledger_and_trends"
down_revision: str | None = "0004_reward_review_verdicts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("ai_call_ledger") as batch_op:
        batch_op.add_column(
            sa.Column(
                "feature_type",
                sa.String(length=32),
                nullable=False,
                server_default="report_briefing",
            )
        )
        batch_op.add_column(
            sa.Column("target_id", sa.String(length=128), nullable=True)
        )
        batch_op.alter_column(
            "report_id",
            existing_type=sa.String(length=64),
            nullable=True,
        )

    op.execute(
        "UPDATE ai_call_ledger SET target_id = report_id WHERE target_id IS NULL"
    )
    op.create_index(
        "ix_ai_call_ledger_target_id", "ai_call_ledger", ["target_id"]
    )

    op.create_table(
        "ai_feature_caches",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("feature_type", sa.String(length=32), nullable=False),
        sa.Column("target_id", sa.String(length=128), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("model", sa.String(length=64), nullable=False),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("content_json", sa.Text(), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("estimated_usd", sa.Float(), nullable=False),
        sa.Column("estimated_krw", sa.Float(), nullable=False),
        sa.Column("usd_krw_rate", sa.Float(), nullable=False),
        sa.Column("created_at_utc", sa.String(length=40), nullable=False),
        sa.UniqueConstraint(
            "feature_type",
            "target_id",
            "model",
            "prompt_version",
            name="uq_ai_feature_caches_key",
        ),
    )
    op.create_index(
        "ix_ai_feature_caches_target_id", "ai_feature_caches", ["target_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_ai_feature_caches_target_id", table_name="ai_feature_caches")
    op.drop_table("ai_feature_caches")
    op.drop_index("ix_ai_call_ledger_target_id", table_name="ai_call_ledger")
    with op.batch_alter_table("ai_call_ledger") as batch_op:
        batch_op.alter_column(
            "report_id",
            existing_type=sa.String(length=64),
            nullable=False,
        )
        batch_op.drop_column("target_id")
        batch_op.drop_column("feature_type")
