"""mock_test_questions.removal: an admin can drop a faulty question from a test or give it as a bonus

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-16
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0015'
down_revision: str | None = '0014'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('mock_test_questions', sa.Column('removal', sa.String(length=8), nullable=True))
    op.add_column('mock_test_questions', sa.Column('removed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('mock_test_questions', sa.Column('removed_note', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('mock_test_questions', 'removed_note')
    op.drop_column('mock_test_questions', 'removed_at')
    op.drop_column('mock_test_questions', 'removal')
