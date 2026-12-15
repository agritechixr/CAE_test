from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.db import get_db
from app.models import ExamCategory, Examination, ExaminationSubject, ExamPattern, Subject, Topic
from app.schemas.catalog import ExamCategoryOut, ExaminationDetail, ExaminationSummary, SubjectOut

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
