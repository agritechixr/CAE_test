"""questions.checked_at / checked_by_id: an admin checked the question on the Check questions screen

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-17
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0017'
down_revision: str | None = '0016'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('questions', sa.Column('checked_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('questions', sa.Column('checked_by_id', sa.Uuid(), nullable=True))
    op.create_index(op.f('ix_questions_checked_at'), 'questions', ['checked_at'])


def downgrade() -> None:
    op.drop_index(op.f('ix_questions_checked_at'), table_name='questions')
    op.drop_column('questions', 'checked_by_id')
    op.drop_column('questions', 'checked_at')
