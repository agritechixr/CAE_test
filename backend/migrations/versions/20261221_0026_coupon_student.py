"""coupons.user_id: a coupon only one student can use

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-21
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0026'
down_revision: str | None = '0025'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('coupons', sa.Column('user_id', sa.Uuid(), nullable=True))
    op.create_index('ix_coupons_user_id', 'coupons', ['user_id'])


def downgrade() -> None:
    op.drop_index('ix_coupons_user_id', table_name='coupons')
    op.drop_column('coupons', 'user_id')
