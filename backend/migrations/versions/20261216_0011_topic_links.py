"""syllabus crosswalk: topic links between exam syllabi

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-16
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0011'
down_revision: str | None = '0010'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'topic_links',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('topic_id', sa.Integer(), nullable=False),
        sa.Column('linked_topic_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['topic_id'], ['topics.id'], name=op.f('fk_topic_links_topic_id_topics'),
                                ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['linked_topic_id'], ['topics.id'],
                                name=op.f('fk_topic_links_linked_topic_id_topics'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_topic_links')),
        sa.UniqueConstraint('topic_id', 'linked_topic_id', name=op.f('uq_topic_links_topic_id_linked_topic_id')),
    )
    op.create_index(op.f('ix_topic_links_topic_id'), 'topic_links', ['topic_id'])
    op.create_index(op.f('ix_topic_links_linked_topic_id'), 'topic_links', ['linked_topic_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_topic_links_linked_topic_id'), table_name='topic_links')
    op.drop_index(op.f('ix_topic_links_topic_id'), table_name='topic_links')
    op.drop_table('topic_links')
