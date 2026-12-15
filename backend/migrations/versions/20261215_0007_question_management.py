"""question management: CSV user ids, review notes, admin-edited catalogue rows

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-15
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0007'
down_revision: str | None = '0006'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Accounts live in the CSV user store, so these columns hold CSV user ids.
USER_FKS = [
    ('questions', 'created_by_id'),
    ('questions', 'reviewed_by_id'),
    ('question_media', 'uploaded_by_id'),
    ('question_revisions', 'changed_by_id'),
]
CATALOGUE = ['examinations', 'subjects', 'topics']


def upgrade() -> None:
    for table, column in USER_FKS:
        op.drop_constraint(f'fk_{table}_{column}_users', table, type_='foreignkey')
    op.add_column('questions', sa.Column('review_note', sa.Text(), nullable=True))
    for table in CATALOGUE:
        op.add_column(table, sa.Column('admin_edited', sa.Boolean(), server_default=sa.false(), nullable=False))
        op.alter_column(table, 'admin_edited', server_default=None)


def downgrade() -> None:
    for table in CATALOGUE:
        op.drop_column(table, 'admin_edited')
    op.drop_column('questions', 'review_note')
    # Fails if questions reference CSV users that are not in the users table.
    for table, column in USER_FKS:
        op.create_foreign_key(f'fk_{table}_{column}_users', table, 'users', [column], ['id'])
