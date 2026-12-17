from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.db import get_db
from app.models import (
    ExamCategory, Examination, ExaminationSubject, ExamPattern, MockTest, MockTestSection, Subject, Topic,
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


@router.get("/catalog/tests", response_model=list[PublicTestCard])
def public_tests(exam: str | None = Query(None, max_length=40), db: Session = Depends(get_db)):
    """Published, released tests of active examinations: what the home page offers.

    No sign-in needed and nothing about the questions themselves; taking a test still needs an account.
    """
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
            subject=subjects.get(t.subject_id), topic=topics.get(t.topic_id), demo=free_demos.get(t.id),
            unlock_with=[UnlockOption(slug=s.slug, title=s.title, price_paise=s.price_paise, is_free=s.is_free)
                         for s in packs.get(t.id, [])]))
    return out
