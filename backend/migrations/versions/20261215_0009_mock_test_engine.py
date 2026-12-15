"""mock test engine: frozen question snapshots, attempts keyed by CSV user ids

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-15
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0009'
down_revision: str | None = '0008'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Accounts live in the CSV user store: test authors and students are CSV user ids.
    op.drop_constraint(op.f('fk_mock_tests_created_by_id_users'), 'mock_tests', type_='foreignkey')
    op.drop_constraint(op.f('fk_attempts_user_id_users'), 'attempts', type_='foreignkey')

    op.add_column('mock_tests', sa.Column('published_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('mock_test_questions', sa.Column(
        'snapshot', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True))
    op.add_column('attempts', sa.Column('attempt_number', sa.Integer(), nullable=False, server_default='1'))
    op.alter_column('attempts', 'attempt_number', server_default=None)
    # Answers are stored as option positions in the frozen snapshot, not option row ids
    # (option rows are recreated when a question is edited).
    op.alter_column('attempt_responses', 'selected_option_ids', new_column_name='selected_positions')


def downgrade() -> None:
    op.alter_column('attempt_responses', 'selected_positions', new_column_name='selected_option_ids')
    op.drop_column('attempts', 'attempt_number')
    op.drop_column('mock_test_questions', 'snapshot')
    op.drop_column('mock_tests', 'published_at')
    op.create_foreign_key(op.f('fk_attempts_user_id_users'), 'attempts', 'users', ['user_id'], ['id'])
    op.create_foreign_key(op.f('fk_mock_tests_created_by_id_users'), 'mock_tests', 'users', ['created_by_id'], ['id'])
