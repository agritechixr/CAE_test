import threading
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.core.db import get_db
from app.models import (
    ExamCategory, Examination, ExaminationSubject, ExamPattern, MockTest, MockTestQuestion, MockTestSection, Subject,
    TestSeries, TestSeriesItem, Topic,
)
from app.models.enums import PublishStatus
from app.commerce import service as commerce
from app.mocktests import demo as demos, engine
from app.schemas.catalog import ExamCategoryOut, ExaminationDetail, ExaminationSummary, SubjectOut
from app.schemas.mocktests import PublicTestCard, UnlockOption

router = APIRouter(tags=["catalog"])

_topic_tree = selectinload(Subject.topics).selectinload(Topic.subtopics)


@router.get("/examinations", response_model=list[ExaminationSummary])
def list_examinations(db: Session = Depends(get_db)):
    stmt = select(Examination).where(Examination.is_active).order_by(Examination.display_order)
    return db.scalars(stmt).all()


@router.get("/exam-categories", response_model=list[ExamCategoryOut])
def list_exam_categories(db: Session = Depends(get_db)):
    """Categories with their active examinations; empty categories are left out."""
    stmt = (
        select(ExamCategory)
        .order_by(ExamCategory.display_order)
        .options(selectinload(ExamCategory.examinations.and_(Examination.is_active)))
    )
    return [c for c in db.scalars(stmt).all() if c.examinations]


@router.get("/examinations/{code}", response_model=ExaminationDetail)
def get_examination(code: str, db: Session = Depends(get_db)):
    stmt = (
        select(Examination)
        .where(Examination.code == code.upper(), Examination.is_active)
        .options(
            selectinload(Examination.patterns.and_(ExamPattern.is_active)).selectinload(ExamPattern.marking_scheme),
            selectinload(Examination.subject_links).selectinload(ExaminationSubject.subject).options(_topic_tree),
            selectinload(Examination.syllabus_documents),
            selectinload(Examination.category),
        )
    )
    exam = db.scalars(stmt).one_or_none()
    if exam is None:
        raise HTTPException(404, "Examination not found")
    return exam


@router.get("/subjects", response_model=list[SubjectOut])
def list_subjects(db: Session = Depends(get_db)):
    return db.scalars(select(Subject).order_by(Subject.display_order).options(_topic_tree)).all()


# The public test list takes over a second to build (every test's questions are counted), and every public page
# needs it. It is kept until anything it is built from changes: a cheap fingerprint of the tests, their questions,
# packs, exams and scheduled releases is checked on each request (a few milliseconds).
_tests_cache: dict[str | None, tuple[tuple, list[PublicTestCard]]] = {}
_tests_lock = threading.Lock()


def _fingerprint(db: Session) -> tuple:
    now = clock.now()
    tests = db.execute(select(func.count(), func.max(MockTest.updated_at),
                              func.count().filter(or_(MockTest.release_at.is_(None), MockTest.release_at <= now)))
                       .select_from(MockTest)).one()
    questions = db.execute(select(func.count(), func.max(MockTestQuestion.id), func.sum(MockTestQuestion.marks))
                           .select_from(MockTestQuestion)).one()
    items = db.execute(select(func.count(), func.max(TestSeriesItem.id), func.sum(TestSeriesItem.mock_test_id))
                       .select_from(TestSeriesItem)).one()
    series = db.scalar(select(func.max(TestSeries.updated_at)))
    exams = db.execute(select(func.max(Examination.updated_at), func.count().filter(Examination.is_active))).one()
    return (*tests, *questions, *items, series, *exams)


@router.get("/catalog/tests", response_model=list[PublicTestCard])
def public_tests(exam: str | None = Query(None, max_length=40), db: Session = Depends(get_db)):
    """Published, released tests of active examinations: what the home page offers.

    No sign-in needed and nothing about the questions themselves; taking a test still needs an account.
    """
    key = exam.upper() if exam else None
    mark = _fingerprint(db)
    hit = _tests_cache.get(key)
    if hit and hit[0] == mark:
        return hit[1]
    out = _build_public_tests(db, key)
    with _tests_lock:
        _tests_cache[key] = (mark, out)
    return out


def _build_public_tests(db: Session, exam: str | None) -> list[PublicTestCard]:
    query = (select(MockTest)
             .join(Examination, Examination.id == MockTest.examination_id)
             .where(MockTest.status == PublishStatus.PUBLISHED, Examination.is_active, MockTest.demo_of_id.is_(None))
             .options(selectinload(MockTest.sections).selectinload(MockTestSection.questions)))
    if exam:
        query = query.where(Examination.code == exam.upper())
    tests = [t for t in db.scalars(query.order_by(MockTest.pyq_year.desc().nulls_last(), MockTest.title))
             if engine.is_open(t)]
    exams = {e.id: e for e in db.scalars(select(Examination))}
    subjects = {s.id: s.name for s in db.scalars(select(Subject))}
    pattern_ids = {t.exam_pattern_id for t in tests if t.exam_pattern_id}
    patterns = ({p.id: p.name for p in db.scalars(select(ExamPattern).where(ExamPattern.id.in_(pattern_ids)))}
                if pattern_ids else {})
    topic_ids = {t.topic_id for t in tests if t.topic_id}
    topics = {t.id: t.name for t in db.scalars(select(Topic).where(Topic.id.in_(topic_ids)))} if topic_ids else {}
    free_demos = demos.open_demos(db, [t.id for t in tests])
    packs = commerce.series_offering(db, [t.id for t in tests if not t.is_free])
    out = []
    for t in tests:
        items = engine.items(t)
        exam_row = exams[t.examination_id]
        out.append(PublicTestCard(
            slug=t.slug, title=t.title, exam_code=exam_row.code, exam_name=exam_row.short_name, kind=t.kind,
            is_free=t.is_free, duration_minutes=t.duration_minutes, question_count=len(items),
            total_marks=sum((mq.marks for _, _, mq in items), Decimal(0)), pyq_year=t.pyq_year, paper=t.paper,
            pattern=patterns.get(t.exam_pattern_id), subject=subjects.get(t.subject_id), topic=topics.get(t.topic_id), demo=free_demos.get(t.id),
            unlock_with=[UnlockOption(slug=s.slug, title=s.title, price_paise=s.price_paise, is_free=s.is_free)
                         for s in packs.get(t.id, [])],
            hindi=bool(items) and all(engine.hindi_of(exam_row.code, mq.snapshot or {}, t.kind) for _, _, mq in items)))
    return out
