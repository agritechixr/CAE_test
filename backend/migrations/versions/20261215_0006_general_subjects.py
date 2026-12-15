"""mark General Hindi / General Studies subjects of an examination

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-15
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0006'
down_revision: str | None = '0005'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('examination_subjects',
                  sa.Column('is_general', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.alter_column('examination_subjects', 'is_general', server_default=None)


def downgrade() -> None:
    op.drop_column('examination_subjects', 'is_general')
