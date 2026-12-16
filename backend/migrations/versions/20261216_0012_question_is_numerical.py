"""questions.is_numerical: theory or numerical (calculation) question

Existing questions are classified by the same rule new ones use (app/questions/nature.py):
NAT questions are numerical; MCQ/MSQ are guessed from the stem and options. Admins can
correct any guess in the question editor.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-16
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.questions.nature import looks_numerical

revision: str = '0012'
down_revision: str | None = '0011'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('questions', sa.Column('is_numerical', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_index(op.f('ix_questions_is_numerical'), 'questions', ['is_numerical'])
    conn = op.get_bind()
    options: dict[int, list[str]] = {}
    for qid, content in conn.execute(sa.text("SELECT question_id, content FROM question_options ORDER BY position")):
        options.setdefault(qid, []).append(content)
    numerical = [qid for qid, qtype, stem in conn.execute(sa.text("SELECT id, type, stem FROM questions"))
                 if looks_numerical(qtype, stem, options.get(qid, []))]
    if numerical:
        conn.execute(sa.text("UPDATE questions SET is_numerical = true WHERE id IN :ids")
                     .bindparams(sa.bindparam("ids", expanding=True)), {"ids": numerical})


def downgrade() -> None:
    op.drop_index(op.f('ix_questions_is_numerical'), table_name='questions')
    op.drop_column('questions', 'is_numerical')
