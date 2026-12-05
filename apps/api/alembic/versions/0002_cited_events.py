"""Add cited_events_json column to review_reports

Revision ID: 0002_cited_events
Revises: 0001_initial_tables
Create Date: 2026-12-05
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_cited_events"
down_revision: Union[str, None] = "0001_initial_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "review_reports",
        sa.Column("cited_events_json", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("review_reports", "cited_events_json")
