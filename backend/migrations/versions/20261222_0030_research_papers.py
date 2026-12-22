"""research_papers: agriculture research papers for the Research and development section

Revision ID: 0030
Revises: 0029
Create Date: 2026-12-22
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0030'
down_revision: str | None = '0029'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'research_papers',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('source', sa.String(40), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('authors', sa.String(500), nullable=False),
        sa.Column('venue', sa.String(300), nullable=True),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('url', sa.String(1000), nullable=False),
        sa.Column('topic', sa.String(60), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('featured', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('published_on', sa.Date(), nullable=True),
        sa.Column('found_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('decided_by', sa.String(64), nullable=True),
        sa.PrimaryKeyConstraint('id', name='pk_research_papers'),
        sa.UniqueConstraint('url', name='uq_research_papers_url'),
    )
    op.create_index('ix_research_papers_source', 'research_papers', ['source'])
    op.create_index('ix_research_papers_topic', 'research_papers', ['topic'])
    op.create_index('ix_research_papers_status', 'research_papers', ['status'])


def downgrade() -> None:
    op.drop_table('research_papers')
