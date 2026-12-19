"""attempts.pause_count: a test can be paused only a limited number of times

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-19
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0022'
down_revision: str | None = '0021'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('attempts', sa.Column('pause_count', sa.Integer(), server_default='0', nullable=False))


def downgrade() -> None:
    op.drop_column('attempts', 'pause_count')
