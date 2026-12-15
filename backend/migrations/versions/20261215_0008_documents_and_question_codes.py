"""documents library, readable question codes, AI-generated source

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-15
"""
import re
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0008'
down_revision: str | None = '0007'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_SOURCES = "'original', 'previous_year'"
NEW_SOURCES = "'original', 'previous_year', 'ai_generated'"


def upgrade() -> None:
    op.create_table(
        'documents',
        sa.Column('id', sa.BigInteger().with_variant(sa.Integer(), 'sqlite'), autoincrement=True, nullable=False),
        sa.Column('public_id', sa.Uuid(), nullable=False),
        sa.Column('title', sa.String(length=300), nullable=False),
        sa.Column('kind', sa.Enum('pyq_paper', 'answer_key', 'notes', 'other', name='document_kind',
                                  native_enum=False, create_constraint=True, length=32), nullable=False),
        sa.Column('examination_id', sa.BigInteger().with_variant(sa.Integer(), 'sqlite'), nullable=True),
        sa.Column('subject_id', sa.BigInteger().with_variant(sa.Integer(), 'sqlite'), nullable=True),
        sa.Column('year', sa.Integer(), nullable=True),
        sa.Column('paper', sa.String(length=100), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('original_filename', sa.String(length=300), nullable=False),
        sa.Column('storage_key', sa.String(length=500), nullable=False),
        sa.Column('content_type', sa.String(length=100), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('sha256', sa.String(length=64), nullable=False),
        sa.Column('page_count', sa.Integer(), nullable=True),
        sa.Column('uploaded_by_id', sa.Uuid(), nullable=True),
        sa.Column('last_extracted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['examination_id'], ['examinations.id'],
                                name=op.f('fk_documents_examination_id_examinations'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['subject_id'], ['subjects.id'],
                                name=op.f('fk_documents_subject_id_subjects'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_documents')),
        sa.UniqueConstraint('public_id', name=op.f('uq_documents_public_id')),
        sa.UniqueConstraint('storage_key', name=op.f('uq_documents_storage_key')),
        sa.UniqueConstraint('sha256', name=op.f('uq_documents_sha256')),
    )
    op.create_index(op.f('ix_documents_kind'), 'documents', ['kind'])
    op.create_index(op.f('ix_documents_examination_id'), 'documents', ['examination_id'])

    op.add_column('questions', sa.Column('code', sa.String(length=40), nullable=True))
    op.add_column('questions', sa.Column('source_document_id', sa.BigInteger().with_variant(sa.Integer(), 'sqlite'),
                                         nullable=True))
    op.add_column('questions', sa.Column('source_page', sa.Integer(), nullable=True))
    op.create_foreign_key(op.f('fk_questions_source_document_id_documents'), 'questions', 'documents',
                          ['source_document_id'], ['id'], ondelete='SET NULL')
    op.create_index(op.f('ix_questions_source_document_id'), 'questions', ['source_document_id'])

    # Give existing questions readable codes, numbered per subject in creation order.
    conn = op.get_bind()
    rows = conn.execute(sa.text(
        "SELECT q.id, s.code FROM questions q JOIN subjects s ON s.id = q.subject_id ORDER BY q.id")).all()
    counters: dict[str, int] = {}
    for qid, subject_code in rows:
        prefix = "AG-" + re.sub(r"[^A-Z0-9]", "", subject_code.upper())[:8]
        counters[prefix] = counters.get(prefix, 0) + 1
        conn.execute(sa.text("UPDATE questions SET code = :c WHERE id = :i"),
                     {"c": f"{prefix}-{counters[prefix]:04d}", "i": qid})
    op.alter_column('questions', 'code', nullable=False)
    op.create_unique_constraint(op.f('uq_questions_code'), 'questions', ['code'])

    op.drop_constraint(op.f('ck_questions_question_source'), 'questions', type_='check')
    op.create_check_constraint('question_source', 'questions', f"source IN ({NEW_SOURCES})")


def downgrade() -> None:
    # Fails while AI-generated questions exist: change or delete them first.
    op.drop_constraint(op.f('ck_questions_question_source'), 'questions', type_='check')
    op.create_check_constraint('question_source', 'questions', f"source IN ({OLD_SOURCES})")
    op.drop_constraint(op.f('uq_questions_code'), 'questions', type_='unique')
    op.drop_index(op.f('ix_questions_source_document_id'), table_name='questions')
    op.drop_constraint(op.f('fk_questions_source_document_id_documents'), 'questions', type_='foreignkey')
    op.drop_column('questions', 'source_page')
    op.drop_column('questions', 'source_document_id')
    op.drop_column('questions', 'code')
    op.drop_index(op.f('ix_documents_examination_id'), table_name='documents')
    op.drop_index(op.f('ix_documents_kind'), table_name='documents')
    op.drop_table('documents')
