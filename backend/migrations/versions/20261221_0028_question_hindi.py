"""questions.hindi: the Hindi version of a question (Hindi medium)

{"stem": ..., "options": [...], "solution": ... (optional)}. English stays the reference text.

Revision ID: 0028
Revises: 0027
Create Date: 2026-12-21
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0028'
down_revision: str | None = '0027'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('questions', sa.Column('hindi', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('questions', 'hindi')
