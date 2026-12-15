"""allow several papers (patterns) per examination and year

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-15
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0004'
down_revision: str | None = '0003'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('exam_patterns', sa.Column('display_order', sa.Integer(), server_default='0', nullable=False))
    op.alter_column('exam_patterns', 'display_order', server_default=None)
    op.drop_constraint('uq_exam_patterns_examination_id_effective_from_year', 'exam_patterns', type_='unique')
    op.create_unique_constraint(
        op.f('uq_exam_patterns_examination_id_effective_from_year_name'),
        'exam_patterns', ['examination_id', 'effective_from_year', 'name'],
    )


def downgrade() -> None:
    # Fails if an examination has several papers in one year: remove the extra ones first.
    op.drop_constraint(op.f('uq_exam_patterns_examination_id_effective_from_year_name'), 'exam_patterns',
                       type_='unique')
    op.create_unique_constraint(
        'uq_exam_patterns_examination_id_effective_from_year',
        'exam_patterns', ['examination_id', 'effective_from_year'],
    )
    op.drop_column('exam_patterns', 'display_order')
