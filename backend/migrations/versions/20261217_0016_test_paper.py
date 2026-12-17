"""mock_tests.paper: which paper of the exam a previous-year test is; ICAR PG papers moved to ICAR PG

ICAR AIEEA PG sets one paper per subject (Agricultural Engineering, Agronomy, Water Science and
Technology, Plant Biotechnology, ...). The site lists an exam's previous-year papers grouped by this
new column.

Data (each step does nothing where the rows are absent):
- Every previous-year test titled "ICAR AIEEA PG <paper> <year> ..." gets <paper> as its paper.
- Those that were filed under CWC Management Trainee (Technical) move to ICAR PG, with their items in
  the CWC pack moved to the ICAR PG pack (after its own tests). The CWC pack is switched off if that
  leaves it empty. Attempts and results stay with their tests.
- Their questions' previous-year exam becomes ICAR PG; their exam tags (CWC MT kept) do not change.

Run `python -m app.mocktests.demo --one-free-per-section` afterwards to keep one free paper per exam.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-17
"""
import re
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0016'
down_revision: str | None = '0015'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TITLE = re.compile(r"^ICAR AIEEA PG (.+?) (?:19|20)\d\d\b")


def upgrade() -> None:
    op.add_column('mock_tests', sa.Column('paper', sa.String(length=120), nullable=True))
    conn = op.get_bind()
    exams = dict(conn.execute(sa.text("SELECT code, id FROM examinations")).all())
    icar, cwc = exams.get('ICAR_PG'), exams.get('CWC_MT_TECH')

    moved: list[int] = []
    for tid, title, exam_id in conn.execute(sa.text(
            "SELECT id, title, examination_id FROM mock_tests WHERE kind = 'previous_year' ORDER BY id")).all():
        m = TITLE.match(title)
        if not m:
            continue
        conn.execute(sa.text("UPDATE mock_tests SET paper = :p WHERE id = :id"), {"p": m.group(1), "id": tid})
        if icar and exam_id == cwc:
            moved.append(tid)
    if not moved:
        return

    pattern = conn.scalar(sa.text("SELECT id FROM exam_patterns WHERE examination_id = :e ORDER BY id LIMIT 1"),
                          {"e": icar})
    ids = sa.bindparam("ids", expanding=True)
    conn.execute(sa.text("UPDATE mock_tests SET examination_id = :e, exam_pattern_id = COALESCE(:p, exam_pattern_id) "
                         "WHERE id IN :ids OR demo_of_id IN :ids").bindparams(ids),
                 {"e": icar, "p": pattern, "ids": moved})

    # Pack items: CWC pack -> ICAR PG pack, after its own tests, by paper then newest year first.
    icar_pack = conn.scalar(sa.text("SELECT id FROM test_series WHERE examination_id = :e ORDER BY id LIMIT 1"),
                            {"e": icar})
    if icar_pack:
        have = {r[0] for r in conn.execute(sa.text("SELECT mock_test_id FROM test_series_items WHERE series_id = :s"),
                                           {"s": icar_pack})}
        pos = conn.scalar(sa.text("SELECT COALESCE(MAX(position), -1) FROM test_series_items WHERE series_id = :s"),
                          {"s": icar_pack})
        rows = conn.execute(sa.text(
            "SELECT i.id, i.mock_test_id FROM test_series_items i JOIN test_series s ON s.id = i.series_id "
            "JOIN mock_tests t ON t.id = i.mock_test_id WHERE s.examination_id = :c AND i.mock_test_id IN :ids "
            "ORDER BY t.paper, t.pyq_year DESC, t.title").bindparams(ids), {"c": cwc, "ids": moved}).all()
        for item_id, test_id in rows:
            if test_id in have:
                conn.execute(sa.text("DELETE FROM test_series_items WHERE id = :i"), {"i": item_id})
                continue
            pos += 1
            conn.execute(sa.text("UPDATE test_series_items SET series_id = :s, position = :p WHERE id = :i"),
                         {"s": icar_pack, "p": pos, "i": item_id})
        conn.execute(sa.text(
            "UPDATE test_series SET is_active = false WHERE examination_id = :c "
            "AND NOT EXISTS (SELECT 1 FROM test_series_items i WHERE i.series_id = test_series.id)"), {"c": cwc})

    # Their questions are ICAR PG previous-year questions.
    conn.execute(sa.text(
        "UPDATE questions SET pyq_examination_id = :e WHERE pyq_examination_id = :c AND source = 'previous_year' "
        "AND id IN (SELECT question_id FROM mock_test_questions WHERE mock_test_id IN :ids)").bindparams(ids),
        {"e": icar, "c": cwc, "ids": moved})


def downgrade() -> None:
    op.drop_column('mock_tests', 'paper')
