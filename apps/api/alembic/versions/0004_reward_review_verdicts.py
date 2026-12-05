"""add reward review verdicts scope and reward_cases_json

Revision ID: 0004_reward_review_verdicts
Revises: 0003_ai_briefings_and_ledger
Create Date: 2026-12-05 14:40:00

Verdict mapping relationship between general triage and reward-duplicate review:
- Existing `triage_feedback` rows keep their original verdict (`false_positive`,
  `needs_investigation`, `intended_patch`, `ingestion_bug`) with
  `review_scope = 'general'` and `mapped_general_verdict = verdict`.
- Reward-duplicate review verdicts (`normal_grant`, `log_duplicate_only`,
  `actual_duplicate_grant`, `insufficient_record`) are stored with
  `review_scope = 'reward_duplicate'` and also record `mapped_general_verdict`:
    * normal_grant -> false_positive
    * log_duplicate_only -> ingestion_bug
    * actual_duplicate_grant -> needs_investigation
    * insufficient_record -> needs_investigation
"""

from collections.abc import Sequence
from alembic import op
import sqlalchemy as sa


revision: str = "0004_reward_review_verdicts"
down_revision: str | None = "0003_ai_briefings_and_ledger"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "review_reports",
        sa.Column("reward_cases_json", sa.Text(), nullable=True),
    )
    op.add_column(
        "triage_feedback",
        sa.Column(
            "review_scope",
            sa.String(length=32),
            nullable=False,
            server_default="general",
        ),
    )
    op.add_column(
        "triage_feedback",
        sa.Column("mapped_general_verdict", sa.String(length=32), nullable=True),
    )
    op.execute(
        "UPDATE triage_feedback SET mapped_general_verdict = verdict "
        "WHERE mapped_general_verdict IS NULL"
    )


def downgrade() -> None:
    op.drop_column("triage_feedback", "mapped_general_verdict")
    op.drop_column("triage_feedback", "review_scope")
    op.drop_column("review_reports", "reward_cases_json")
