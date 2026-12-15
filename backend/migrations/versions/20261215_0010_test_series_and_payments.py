"""test series and payments: CSV user ids, order snapshots, entitlement notes

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-15
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0010'
down_revision: str | None = '0009'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Students live in the CSV user store.
    op.drop_constraint(op.f('fk_orders_user_id_users'), 'orders', type_='foreignkey')
    op.drop_constraint(op.f('fk_entitlements_user_id_users'), 'entitlements', type_='foreignkey')
    op.create_index(op.f('ix_entitlements_user_id'), 'entitlements', ['user_id'])
    # Deleting a series removes the access rows that point to it.
    op.drop_constraint(op.f('fk_entitlements_series_id_test_series'), 'entitlements', type_='foreignkey')
    op.create_foreign_key(op.f('fk_entitlements_series_id_test_series'), 'entitlements', 'test_series',
                          ['series_id'], ['id'], ondelete='CASCADE')

    op.add_column('orders', sa.Column('series_title', sa.String(length=300), nullable=True))
    op.add_column('orders', sa.Column('validity_days', sa.Integer(), nullable=True))
    op.add_column('orders', sa.Column('provider', sa.String(length=20), nullable=False, server_default='razorpay'))
    op.alter_column('orders', 'provider', server_default=None)
    op.add_column('orders', sa.Column('failure_reason', sa.String(length=300), nullable=True))
    op.add_column('entitlements', sa.Column('note', sa.String(length=300), nullable=True))


def downgrade() -> None:
    op.drop_column('entitlements', 'note')
    op.drop_column('orders', 'failure_reason')
    op.drop_column('orders', 'provider')
    op.drop_column('orders', 'validity_days')
    op.drop_column('orders', 'series_title')
    op.drop_constraint(op.f('fk_entitlements_series_id_test_series'), 'entitlements', type_='foreignkey')
    op.create_foreign_key(op.f('fk_entitlements_series_id_test_series'), 'entitlements', 'test_series',
                          ['series_id'], ['id'])
    op.drop_index(op.f('ix_entitlements_user_id'), table_name='entitlements')
    op.create_foreign_key(op.f('fk_entitlements_user_id_users'), 'entitlements', 'users', ['user_id'], ['id'],
                          ondelete='CASCADE')
    op.create_foreign_key(op.f('fk_orders_user_id_users'), 'orders', 'users', ['user_id'], ['id'])
