"""question_stats (difficulty from attempts), reviews, push_subscriptions and push_outbox

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-20
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0025'
down_revision: str | None = '0024'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'question_stats',
        sa.Column('question_id', sa.BigInteger(), nullable=False),
        sa.Column('seen', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('answered', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('correct', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('time_seconds', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('allowance_seconds', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('score', sa.Numeric(5, 3), nullable=True),
        sa.Column('level', sa.String(10), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['question_id'], ['questions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('question_id'),
    )
    op.create_index('ix_question_stats_level', 'question_stats', ['level'])
    op.create_table(
        'reviews',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String(80), nullable=False),
        sa.Column('exam_code', sa.String(40), nullable=True),
        sa.Column('rating', sa.Integer(), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('tests_taken', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status', sa.String(16), nullable=False, server_default='pending'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('decided_by', sa.Uuid(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id'),
        sa.CheckConstraint('rating BETWEEN 1 AND 5', name='review_rating'),
    )
    op.create_index('ix_reviews_status', 'reviews', ['status'])
    op.create_table(
        'push_subscriptions',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('endpoint', sa.Text(), nullable=False),
        sa.Column('p256dh', sa.String(200), nullable=False),
        sa.Column('auth', sa.String(100), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=True),
        sa.Column('exam_codes', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('last_sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('failures', sa.Integer(), nullable=False, server_default='0'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('endpoint'),
    )
    op.create_table(
        'push_outbox',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('kind', sa.String(20), nullable=False),
        sa.Column('exam_code', sa.String(40), nullable=True),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('body', sa.Text(), nullable=False, server_default=''),
        sa.Column('url', sa.String(500), nullable=False, server_default='/'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('sent_count', sa.Integer(), nullable=False, server_default='0'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_push_outbox_created_at', 'push_outbox', ['created_at'])
    op.create_index('ix_push_outbox_sent_at', 'push_outbox', ['sent_at'])


def downgrade() -> None:
    op.drop_index('ix_push_outbox_sent_at', table_name='push_outbox')
    op.drop_index('ix_push_outbox_created_at', table_name='push_outbox')
    op.drop_table('push_outbox')
    op.drop_table('push_subscriptions')
    op.drop_index('ix_reviews_status', table_name='reviews')
    op.drop_table('reviews')
    op.drop_index('ix_question_stats_level', table_name='question_stats')
    op.drop_table('question_stats')
