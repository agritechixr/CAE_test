"""allow several syllabus documents per examination and year

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-15
"""
from collections.abc import Sequence

from alembic import op


revision: str = '0005'
down_revision: str | None = '0004'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint('uq_syllabus_documents_examination_id_year', 'syllabus_documents', type_='unique')
    op.create_unique_constraint(op.f('uq_syllabus_documents_examination_id_url'), 'syllabus_documents',
                                ['examination_id', 'url'])


def downgrade() -> None:
    # Fails if an examination has two documents for one year: remove the extra ones first.
    op.drop_constraint(op.f('uq_syllabus_documents_examination_id_url'), 'syllabus_documents', type_='unique')
    op.create_unique_constraint('uq_syllabus_documents_examination_id_year', 'syllabus_documents',
                                ['examination_id', 'year'])
