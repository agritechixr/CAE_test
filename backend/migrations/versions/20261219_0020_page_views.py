"""page_views for the owner's visitor statistics; contact_messages.created_at with time zone

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-19
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0020'
down_revision: str | None = '0019'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'page_views',
        sa.Column('id', sa.BigInteger().with_variant(sa.Integer(), 'sqlite'), autoincrement=True, nullable=False),
        sa.Column('visitor_id', sa.String(length=40), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=True),
        sa.Column('path', sa.String(length=300), nullable=False),
        sa.Column('referrer', sa.String(length=120), nullable=True),
        sa.Column('utm_source', sa.String(length=80), nullable=True),
        sa.Column('device', sa.String(length=10), nullable=False),
        sa.Column('country', sa.String(length=2), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_page_views')),
    )
    op.create_index('ix_page_views_created_at', 'page_views', ['created_at'])
    op.create_index(op.f('ix_page_views_visitor_id'), 'page_views', ['visitor_id'])
    op.create_index(op.f('ix_page_views_user_id'), 'page_views', ['user_id'])
    # Stored in server local time so far; keep the same moments, now with their time zone (like every other table).
    op.alter_column('contact_messages', 'created_at', type_=sa.DateTime(timezone=True),
                    existing_nullable=False, existing_server_default=sa.text('now()'))


def downgrade() -> None:
    op.alter_column('contact_messages', 'created_at', type_=sa.DateTime(), existing_nullable=False)
    op.drop_index(op.f('ix_page_views_user_id'), table_name='page_views')
    op.drop_index(op.f('ix_page_views_visitor_id'), table_name='page_views')
    op.drop_index('ix_page_views_created_at', table_name='page_views')
    op.drop_table('page_views')
