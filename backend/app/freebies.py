"""Free things for visitors who have not signed up: ten questions to try, and the previous-year question pages.

**Try 10 questions** (``/try/CODE``): ten MCQs from the exam's free tests (already free to everyone signed in, so
nothing paid is given away), the same ten for everyone that day, checked on the server. The visitor then signs
in for a full test with rank.

**Previous-year question pages** (``/pyq/...``): every published previous-year question of the Agricultural
Engineering exams as its own public page, with the answer and our worked solution where there is one, for
students who search for a question. The official question text is kept; the answers and solutions are ours.
"""
import random
import re
from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Examination, MockTest, MockTestQuestion, MockTestSection, Question
from app.models.enums import PublishStatus, QuestionSource, QuestionStatus, QuestionType
from app.practice import QUIZ_EXAMS

TRY_SIZE = 10


# ---------------- try 10 questions ----------------

def _no_image(q: Question) -> bool:
    return "![" not in q.stem and not any("![" in o.content for o in q.options)


def try_questions(db: Session, code: str, day: date) -> list[Question]:
    """Ten MCQs from the exam's free tests, fixed by the date (empty if the exam has no free test)."""
    ids = list(db.scalars(
        select(MockTestQuestion.question_id).distinct()
        .join(MockTestSection, MockTestSection.id == MockTestQuestion.section_id)
        .join(MockTest, MockTest.id == MockTestSection.mock_test_id)
        .join(Examination, Examination.id == MockTest.examination_id)
        .join(Question, Question.id == MockTestQuestion.question_id)
        .where(Examination.code == code.upper(), MockTest.status == PublishStatus.PUBLISHED, MockTest.is_free,
               Question.type == QuestionType.MCQ, Question.status == QuestionStatus.PUBLISHED)
        .order_by(MockTestQuestion.question_id)))
    rng = random.Random(f"try-{code.upper()}-{day.isoformat()}")
    rng.shuffle(ids)
    out: list[Question] = []
    for chunk in (ids[i:i + 40] for i in range(0, len(ids), 40)):
        rows = {q.id: q for q in db.scalars(select(Question).where(Question.id.in_(chunk))
                                           .options(selectinload(Question.options)))}
        out += [rows[i] for i in chunk if i in rows and _no_image(rows[i])]
        if len(out) >= TRY_SIZE:
            break
    return out[:TRY_SIZE]


# ---------------- previous-year question pages ----------------

def pyq_filter():
    """Published previous-year questions of the Agricultural Engineering exams (ICAR PG: only its engineering
    papers; other subjects' papers are kept for those students)."""
    exam_ids = select(Examination.id).where(Examination.code.in_(QUIZ_EXAMS), Examination.is_active)
    return (Question.status == QuestionStatus.PUBLISHED, Question.source == QuestionSource.PREVIOUS_YEAR,
            Question.pyq_examination_id.in_(exam_ids), or_(~Question.code.startswith("ICPG"), Question.code.is_(None)))


def number(q: Question) -> int | None:
    """The question's number in its paper ("GATE AG 2023, Q.34" -> 34)."""
    m = re.search(r"Q\.?\s*(\d+)", q.pyq_reference or "")
    return int(m.group(1)) if m else None


def paper_questions(db: Session, exam_id: int, year: int) -> list[Question]:
    qs = list(db.scalars(select(Question).where(*pyq_filter(), Question.pyq_examination_id == exam_id,
                                                Question.pyq_year == year)
                         .options(selectinload(Question.options))))
    return sorted(qs, key=lambda q: (number(q) is None, number(q) or 0, q.id))
