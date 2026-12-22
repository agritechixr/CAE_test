"""news_items: agriculture news for the Current Affairs page (approved by an admin before it is shown)

Revision ID: 0029
Revises: 0028
Create Date: 2026-12-22
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0029'
down_revision: str | None = '0028'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'news_items',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('source', sa.String(40), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('url', sa.String(1000), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('category', sa.String(60), nullable=True),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('news_date', sa.Date(), nullable=False),
        sa.Column('found_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('decided_by', sa.String(64), nullable=True),
        sa.UniqueConstraint('source', 'url', name='uq_news_items_source_url'),
        sa.PrimaryKeyConstraint('id', name='pk_news_items'),
    )
    op.create_index('ix_news_items_source', 'news_items', ['source'])
    op.create_index('ix_news_items_status', 'news_items', ['status'])
    op.create_index('ix_news_items_news_date', 'news_items', ['news_date'])


def downgrade() -> None:
    op.drop_table('news_items')
