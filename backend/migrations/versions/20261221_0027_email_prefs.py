"""email_prefs: the weekly student email, and who turned it off

Revision ID: 0027
Revises: 0026
Create Date: 2026-12-21
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0027'
down_revision: str | None = '0026'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'email_prefs',
        sa.Column('user_id', sa.Uuid(), primary_key=True),
        sa.Column('weekly', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('weekly_sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('email_prefs')
