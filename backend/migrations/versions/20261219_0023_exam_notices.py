"""exam_notices and notice_sources: exam notifications read from official websites, shown after admin approval

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-19
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0023'
down_revision: str | None = '0022'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'exam_notices',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('source', sa.String(length=40), nullable=False),
        sa.Column('exam_code', sa.String(length=40), nullable=True),
        sa.Column('title', sa.String(length=500), nullable=False),
        sa.Column('url', sa.String(length=1000), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('relevant', sa.Boolean(), nullable=False),
        sa.Column('published_on', sa.Date(), nullable=True),
        sa.Column('show_until', sa.Date(), nullable=True),
        sa.Column('found_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('decided_by', sa.String(length=64), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_exam_notices')),
        sa.UniqueConstraint('source', 'url', name=op.f('uq_exam_notices_source')),
    )
    op.create_index(op.f('ix_exam_notices_source'), 'exam_notices', ['source'])
    op.create_index(op.f('ix_exam_notices_status'), 'exam_notices', ['status'])
    op.create_index(op.f('ix_exam_notices_found_at'), 'exam_notices', ['found_at'])
    op.create_table(
        'notice_sources',
        sa.Column('code', sa.String(length=40), nullable=False),
        sa.Column('last_run_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_ok_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_found', sa.Integer(), nullable=False),
        sa.Column('last_new', sa.Integer(), nullable=False),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('code', name=op.f('pk_notice_sources')),
    )


def downgrade() -> None:
    op.drop_table('notice_sources')
    op.drop_index(op.f('ix_exam_notices_found_at'), table_name='exam_notices')
    op.drop_index(op.f('ix_exam_notices_status'), table_name='exam_notices')
    op.drop_index(op.f('ix_exam_notices_source'), table_name='exam_notices')
    op.drop_table('exam_notices')
