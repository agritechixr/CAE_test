"""Public, no sign-in: today's free GATE AG mock, ten questions to try, and the previous-year question pages."""
import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.db import get_db
from app.freebies import number, paper_questions, pyq_filter, try_questions
from app.models import Examination, Question
from app.mocktests import daily, engine
from app.schemas.mocktests import PaperOption
from app.schemas.practice import DailyQuiz, QuizAnswer, QuizAnswerIn, QuizQuestion, QuizResult

router = APIRouter(tags=["free"])


# ---------------- today's free GATE AG mock ----------------

class DailyMock(BaseModel):
    slug: str
    title: str
    exam_code: str
    exam_name: str
    kind: str
    question_count: int
    duration_minutes: int
    opens_at: datetime
    closes_at: datetime
    open: bool


@router.get("/daily-mock", response_model=DailyMock | None)
def daily_mock(db: Session = Depends(get_db)):
    day = daily.today()
    t = daily.for_day(db, day)
    if t is None:
        return None
    opens, closes = daily.window(day)
    exam = db.get(Examination, t.examination_id)
    return DailyMock(slug=t.slug, title=t.title, exam_code=exam.code, exam_name=exam.short_name,
                     kind=getattr(t.kind, "value", str(t.kind)), question_count=len(engine.items(t)),
                     duration_minutes=t.duration_minutes, opens_at=opens, closes_at=closes,
                     open=opens <= clock.now() < closes)


# ---------------- try 10 questions ----------------

def _try_day(day: date | None) -> date:
    today = daily.today()
    day = day or today
    if day not in (today, today - timedelta(days=1)):  # yesterday's set can still be checked just after midnight
        raise HTTPException(409, "These questions have changed. Refresh the page for today's ten.")
    return day


def _exam(db: Session, code: str) -> Examination:
    exam = db.scalar(select(Examination).where(Examination.code == code.upper(), Examination.is_active))
    if exam is None:
        raise HTTPException(404, "Exam not found.")
    return exam


@router.get("/try/{code}", response_model=DailyQuiz)
def try_ten(code: str, db: Session = Depends(get_db)):
    exam = _exam(db, code)
    day = daily.today()
    return DailyQuiz(date=day, questions=[
        QuizQuestion(id=q.public_id, exam=exam.short_name, stem=q.stem,
                     options=[PaperOption(position=o.position, content=o.content) for o in q.options])
        for q in try_questions(db, exam.code, day)])


@router.post("/try/{code}/answers", response_model=QuizResult)
def check_try(code: str, body: QuizAnswerIn, db: Session = Depends(get_db)):
    exam = _exam(db, code)
    day = _try_day(body.date)
    out = []
    for q in try_questions(db, exam.code, day):
        correct = next((o.position for o in q.options if o.is_correct), 0)
        chosen = body.answers.get(q.public_id)
        out.append(QuizAnswer(id=q.public_id, chosen=chosen, correct_position=correct, correct=chosen == correct,
                              solution=q.solution))
    return QuizResult(date=day, score=sum(a.correct for a in out), total=len(out), answers=out)


# ---------------- previous-year question pages ----------------

class PyqYear(BaseModel):
    year: int
    count: int


class PyqExam(BaseModel):
    code: str
    name: str
    short_name: str
    years: list[PyqYear]


class PyqRow(BaseModel):
    id: uuid.UUID
    number: int | None
    type: str
    stem: str


class PyqPaper(BaseModel):
    code: str
    short_name: str
    name: str
    year: int
    questions: list[PyqRow]


class PyqOption(BaseModel):
    position: int
    content: str
    is_correct: bool


class PyqLink(BaseModel):
    id: uuid.UUID
    number: int | None


class PyqQuestion(BaseModel):
    id: uuid.UUID
    code: str
    short_name: str
    year: int
    number: int | None
    type: str
    stem: str
    options: list[PyqOption]
    nat_answer_min: Decimal | None
    nat_answer_max: Decimal | None
    nat_unit: str | None
    solution: str | None
    prev: PyqLink | None
    next: PyqLink | None


@router.get("/pyq", response_model=list[PyqExam])
def pyq_exams(db: Session = Depends(get_db)):
    rows = db.execute(select(Question.pyq_examination_id, Question.pyq_year, func.count())
                      .where(*pyq_filter()).group_by(Question.pyq_examination_id, Question.pyq_year)).all()
    exams = {e.id: e for e in db.scalars(select(Examination))}
    out: dict[int, PyqExam] = {}
    for exam_id, year, n in rows:
        e = exams[exam_id]
        out.setdefault(exam_id, PyqExam(code=e.code, name=e.name, short_name=e.short_name, years=[])).years.append(
            PyqYear(year=year, count=n))
    for x in out.values():
        x.years.sort(key=lambda y: -y.year)
    return sorted(out.values(), key=lambda x: x.short_name)


@router.get("/pyq/ids", response_model=list[uuid.UUID])
def pyq_ids(db: Session = Depends(get_db)):
    """Every question page, for the sitemap."""
    return list(db.scalars(select(Question.public_id).where(*pyq_filter()).order_by(Question.id)))


@router.get("/pyq/paper/{code}/{year}", response_model=PyqPaper)
def pyq_paper(code: str, year: int, db: Session = Depends(get_db)):
    exam = _exam(db, code)
    qs = paper_questions(db, exam.id, year)
    if not qs:
        raise HTTPException(404, "No questions for this paper.")
    return PyqPaper(code=exam.code, short_name=exam.short_name, name=exam.name, year=year,
                    questions=[PyqRow(id=q.public_id, number=number(q), type=getattr(q.type, "value", str(q.type)),
                                      stem=q.stem) for q in qs])


@router.get("/pyq/q/{public_id}", response_model=PyqQuestion)
def pyq_question(public_id: uuid.UUID, db: Session = Depends(get_db)):
    q = db.scalar(select(Question).where(*pyq_filter(), Question.public_id == public_id))
    if q is None:
        raise HTTPException(404, "Question not found.")
    exam = db.get(Examination, q.pyq_examination_id)
    paper = paper_questions(db, exam.id, q.pyq_year)
    i = next(k for k, x in enumerate(paper) if x.id == q.id)
    link = lambda x: PyqLink(id=x.public_id, number=number(x))  # noqa: E731
    return PyqQuestion(
        id=q.public_id, code=exam.code, short_name=exam.short_name, year=q.pyq_year, number=number(q),
        type=getattr(q.type, "value", str(q.type)), stem=q.stem,
        options=[PyqOption(position=o.position, content=o.content, is_correct=o.is_correct) for o in q.options],
        nat_answer_min=q.nat_answer_min, nat_answer_max=q.nat_answer_max, nat_unit=q.nat_unit,
        solution=q.solution or None, prev=link(paper[i - 1]) if i > 0 else None,
        next=link(paper[i + 1]) if i + 1 < len(paper) else None)
