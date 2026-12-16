"""mock_tests.demo_of_id: a free demo test made from a few questions of a full test

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-16
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0013'
down_revision: str | None = '0012'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('mock_tests', sa.Column('demo_of_id', sa.BigInteger(), nullable=True))
    op.create_foreign_key(op.f('fk_mock_tests_demo_of_id_mock_tests'), 'mock_tests', 'mock_tests',
                          ['demo_of_id'], ['id'], ondelete='CASCADE')
    op.create_index(op.f('ix_mock_tests_demo_of_id'), 'mock_tests', ['demo_of_id'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_mock_tests_demo_of_id'), table_name='mock_tests')
    op.drop_constraint(op.f('fk_mock_tests_demo_of_id_mock_tests'), 'mock_tests', type_='foreignkey')
    op.drop_column('mock_tests', 'demo_of_id')
