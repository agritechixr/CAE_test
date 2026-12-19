"""attempts.paused_at and paused_seconds: a student can pause a test and resume it later

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-19
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0021'
down_revision: str | None = '0020'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('attempts', sa.Column('paused_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('attempts', sa.Column('paused_seconds', sa.Integer(), server_default='0', nullable=False))


def downgrade() -> None:
    op.drop_column('attempts', 'paused_seconds')
    op.drop_column('attempts', 'paused_at')
