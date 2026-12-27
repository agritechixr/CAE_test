"""option_notes: a short explanation for each option of a theory question

Revision ID: 0031
Revises: 0030
Create Date: 2026-12-27
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0031'
down_revision: str | None = '0030'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('questions', sa.Column('option_notes', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('questions', 'option_notes')
