"""question_reports: students report unclear questions, wrong options or wrong answers

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-16
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0014'
down_revision: str | None = '0013'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'question_reports',
        sa.Column('id', sa.BigInteger().with_variant(sa.Integer(), 'sqlite'), autoincrement=True, nullable=False),
        sa.Column('question_id', sa.BigInteger(), nullable=False),
        sa.Column('mock_test_id', sa.BigInteger(), nullable=True),
        sa.Column('attempt_id', sa.Uuid(), nullable=True),
        sa.Column('question_number', sa.Integer(), nullable=True),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('reason', sa.Enum('unclear', 'wrong_options', 'wrong_answer', 'other', name='report_reason',
                                    native_enum=False, create_constraint=True, length=32), nullable=False),
        sa.Column('comment', sa.Text(), nullable=True),
        sa.Column('status', sa.Enum('open', 'fixed', 'rejected', name='report_status',
                                    native_enum=False, create_constraint=True, length=32), nullable=False),
        sa.Column('admin_reply', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('resolved_by', sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(['question_id'], ['questions.id'],
                                name=op.f('fk_question_reports_question_id_questions'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['mock_test_id'], ['mock_tests.id'],
                                name=op.f('fk_question_reports_mock_test_id_mock_tests'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['attempt_id'], ['attempts.id'],
                                name=op.f('fk_question_reports_attempt_id_attempts'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_question_reports')),
        sa.UniqueConstraint('question_id', 'user_id', name=op.f('uq_question_reports_question_id_user_id')),
    )
    op.create_index(op.f('ix_question_reports_question_id'), 'question_reports', ['question_id'])
    op.create_index(op.f('ix_question_reports_user_id'), 'question_reports', ['user_id'])
    op.create_index(op.f('ix_question_reports_status'), 'question_reports', ['status'])


def downgrade() -> None:
    op.drop_table('question_reports')
