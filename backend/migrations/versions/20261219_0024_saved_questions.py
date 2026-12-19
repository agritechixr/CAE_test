"""saved_questions: questions a student bookmarked from a finished test's review

Revision ID: 0024
Revises: 0023
Create Date: 2026-12-19
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0024'
down_revision: str | None = '0023'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'saved_questions',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('mock_test_question_id', sa.BigInteger(), nullable=False),
        sa.Column('attempt_id', sa.Uuid(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['mock_test_question_id'], ['mock_test_questions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['attempt_id'], ['attempts.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'mock_test_question_id'),
    )
    op.create_index('ix_saved_questions_user_id', 'saved_questions', ['user_id'])


def downgrade() -> None:
    op.drop_index('ix_saved_questions_user_id', table_name='saved_questions')
    op.drop_table('saved_questions')
