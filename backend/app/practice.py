"""The free daily quiz: five previous-year MCQs a day, the same for everyone that day.

Questions come only from published previous-year MCQs of the Agricultural Engineering exams that have a
written solution and no images (previous-year tests are free, so nothing paid is given away). The pick
is fixed by the date, so every visitor gets the same five questions, and changes at midnight India time.
"""
import random
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.models import Examination, Question
from app.models.enums import QuestionSource, QuestionStatus, QuestionType

QUIZ_SIZE = 5
KEEP_DAYS = 7  # earlier days' quizzes stay on the quiz page this long
QUIZ_EXAMS = ("GATE_AG", "ICAR_PG", "BPSC_AE", "RPSC_AE", "UPPSC_AE", "CWC_MT_TECH")
IST = timezone(timedelta(hours=5, minutes=30))


def today() -> date:
    return clock.now().astimezone(IST).date()


def _eligible(db: Session) -> list[int]:
    exam_ids = select(Examination.id).where(Examination.code.in_(QUIZ_EXAMS))
    return list(db.scalars(
        select(Question.id).where(
            Question.status == QuestionStatus.PUBLISHED, Question.type == QuestionType.MCQ,
            Question.source == QuestionSource.PREVIOUS_YEAR, Question.pyq_examination_id.in_(exam_ids),
            Question.solution.is_not(None), Question.solution != "", ~Question.stem.contains("!["),
            # ICAR PG papers of other subjects (dairy, horticulture...) are kept for those students only.
            or_(~Question.code.startswith("ICPG"), Question.code.is_(None)))
        .order_by(Question.id)))


def questions_for(db: Session, day: date) -> list[Question]:
    ids = _eligible(db)
    rng = random.Random(f"daily-quiz-{day.isoformat()}")
    picked = rng.sample(ids, min(QUIZ_SIZE, len(ids)))
    rows = {q.id: q for q in db.scalars(select(Question).where(Question.id.in_(picked))
                                       .options(selectinload(Question.options)))}
    # A question whose option shows an image is skipped (rare); the quiz may then have four.
    return [rows[i] for i in picked if i in rows and not any("![" in o.content for o in rows[i].options)]


def exam_label(db: Session, q: Question) -> str:
    exam = db.get(Examination, q.pyq_examination_id) if q.pyq_examination_id else None
    name = exam.short_name if exam else "Previous year"
    return f"{name} {q.pyq_year}" if q.pyq_year else name
