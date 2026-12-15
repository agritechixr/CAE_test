"""Admin catalogue: examinations, subjects, topics and subtopics.

Rows changed here are marked admin_edited, so re-running the seed script
keeps the admin's version.
"""
import hashlib
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import UserRecord
from app.auth.deps import get_audit_log, require_admin
from app.core.db import get_db
from app.models import (
    ExamCategory,
    Examination,
    ExaminationSubject,
    MockTest,
    Question,
    QuestionExamination,
    Subject,
    Topic,
)

router = APIRouter(prefix="/admin/catalog", tags=["admin: catalogue"])

CODE = r"^[A-Z][A-Z0-9_]{1,39}$"


def _code(v: str) -> str:
    return v.strip().upper()


# ---- schemas ----

class TopicNode(BaseModel):
    id: int
    code: str
    name: str
    question_count: int
    subtopics: list["TopicNode"] = []


class SubjectAdmin(BaseModel):
    id: int
    code: str
    name: str
    description: str | None
    question_count: int
    topics: list[TopicNode]


class ExamSubjectAdmin(BaseModel):
    subject_code: str
    subject_name: str
    is_general: bool


class ExamAdmin(BaseModel):
    code: str
    name: str
    short_name: str
    conducting_body: str | None
    description: str | None
    category_code: str | None
    is_active: bool
    admin_edited: bool
    question_count: int
    subjects: list[ExamSubjectAdmin]


class ExamCreateIn(BaseModel):
    code: str = Field(pattern=CODE)
    name: str = Field(min_length=3, max_length=200)
    short_name: str = Field(min_length=2, max_length=60)
    category_code: str
    conducting_body: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("code", "category_code", mode="before")
    @classmethod
    def _upper(cls, v: str) -> str:
        return _code(v)


class ExamUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=200)
    short_name: str | None = Field(default=None, min_length=2, max_length=60)
    conducting_body: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None


class ExamSubjectIn(BaseModel):
    subject_code: str
    is_general: bool = False


class SubjectCreateIn(BaseModel):
    code: str = Field(pattern=CODE)
    name: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("code", mode="before")
    @classmethod
    def _upper(cls, v: str) -> str:
        return _code(v)


class SubjectUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class TopicCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=300)
    parent_id: int | None = None


class TopicUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=300)
    display_order: int | None = Field(default=None, ge=0, le=10000)


# ---- helpers ----

def _question_counts(db: Session, column) -> dict[int, int]:
    return dict(db.execute(select(column, func.count()).group_by(column)).all())


def _exam_out(db: Session, exam: Examination, counts: dict[int, int]) -> ExamAdmin:
    return ExamAdmin(
        code=exam.code, name=exam.name, short_name=exam.short_name, conducting_body=exam.conducting_body,
        description=exam.description, category_code=exam.category.code if exam.category else None,
        is_active=exam.is_active, admin_edited=exam.admin_edited, question_count=counts.get(exam.id, 0),
        subjects=[ExamSubjectAdmin(subject_code=link.subject.code, subject_name=link.subject.name,
                                   is_general=link.is_general) for link in exam.subject_links],
    )


def _exam_or_404(db: Session, code: str) -> Examination:
    exam = db.scalars(select(Examination).where(Examination.code == code.upper())).one_or_none()
    if exam is None:
        raise HTTPException(404, detail="Examination not found.")
    return exam


def _subject_or_404(db: Session, code: str) -> Subject:
    subject = db.scalars(select(Subject).where(Subject.code == code.upper())).one_or_none()
    if subject is None:
        raise HTTPException(404, detail="Subject not found.")
    return subject


def _topic_code(name: str) -> str:
    base = re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")[:45] or "T"
    return f"{base}_{hashlib.sha1(name.encode()).hexdigest()[:8]}"


def _tree(topics: list[Topic], counts: dict[int, int]) -> list[TopicNode]:
    by_parent: dict[int | None, list[Topic]] = {}
    for t in sorted(topics, key=lambda t: (t.display_order, t.id)):
        by_parent.setdefault(t.parent_id, []).append(t)

    def node(t: Topic) -> TopicNode:
        children = [node(c) for c in by_parent.get(t.id, [])]
        return TopicNode(id=t.id, code=t.code, name=t.name, subtopics=children,
                         question_count=counts.get(t.id, 0) + sum(c.question_count for c in children))

    return [node(t) for t in by_parent.get(None, [])]


def _subject_out(db: Session, subject: Subject) -> SubjectAdmin:
    topics = db.scalars(select(Topic).where(Topic.subject_id == subject.id)).all()
    counts = _question_counts(db, Question.topic_id)
    total = db.scalar(select(func.count()).select_from(Question).where(Question.subject_id == subject.id))
    return SubjectAdmin(id=subject.id, code=subject.code, name=subject.name, description=subject.description,
                        question_count=total, topics=_tree(topics, counts))


# ---- examinations ----

@router.get("/examinations", response_model=list[ExamAdmin])
def list_exams(admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    counts = _question_counts(db, QuestionExamination.examination_id)
    exams = db.scalars(select(Examination).options(
        selectinload(Examination.subject_links).selectinload(ExaminationSubject.subject),
        selectinload(Examination.category),
    ).order_by(Examination.display_order, Examination.id)).all()
    return [_exam_out(db, e, counts) for e in exams]


@router.post("/examinations", response_model=ExamAdmin, status_code=201)
def create_exam(body: ExamCreateIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                audit: CsvAuditLog = Depends(get_audit_log)):
    if db.scalars(select(Examination).where(Examination.code == body.code)).first():
        raise HTTPException(409, detail="An examination with this code already exists.")
    category = db.scalars(select(ExamCategory).where(ExamCategory.code == body.category_code)).one_or_none()
    if category is None:
        raise HTTPException(422, detail="Unknown category.")
    order = (db.scalar(select(func.max(Examination.display_order))) or 0) + 1
    exam = Examination(code=body.code, name=body.name.strip(), short_name=body.short_name.strip(),
                       category_id=category.id, conducting_body=body.conducting_body,
                       description=body.description, display_order=order, admin_edited=True)
    db.add(exam)
    db.commit()
    audit.record(admin.id, "catalog.exam.create", exam.code)
    return _exam_out(db, exam, _question_counts(db, QuestionExamination.examination_id))


@router.patch("/examinations/{code}", response_model=ExamAdmin)
def update_exam(code: str, body: ExamUpdateIn, admin: UserRecord = Depends(require_admin),
                db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    exam = _exam_or_404(db, code)
    changes = body.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(exam, key, value.strip() if isinstance(value, str) else value)
    exam.admin_edited = True
    db.commit()
    audit.record(admin.id, "catalog.exam.update", exam.code, changes)
    return _exam_out(db, exam, _question_counts(db, QuestionExamination.examination_id))


@router.put("/examinations/{code}/subjects", response_model=ExamAdmin)
def set_exam_subjects(code: str, body: list[ExamSubjectIn], admin: UserRecord = Depends(require_admin),
                      db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    exam = _exam_or_404(db, code)
    codes = [b.subject_code.strip().upper() for b in body]
    if len(codes) != len(set(codes)):
        raise HTTPException(422, detail="A subject is listed twice.")
    subjects = {s.code: s for s in db.scalars(select(Subject).where(Subject.code.in_(codes)))}
    missing = [c for c in codes if c not in subjects]
    if missing:
        raise HTTPException(422, detail=f"Unknown subject: {', '.join(missing)}.")
    existing = {link.subject_id: link for link in exam.subject_links}
    # Technical subjects first, then General Hindi / General Studies.
    ordered = [b for b in body if not b.is_general] + [b for b in body if b.is_general]
    keep = set()
    for order, item in enumerate(ordered):
        subject = subjects[item.subject_code.strip().upper()]
        link = existing.get(subject.id)
        if link is None:
            link = ExaminationSubject(examination_id=exam.id, subject_id=subject.id)
            db.add(link)
        link.display_order, link.is_general = order, item.is_general
        keep.add(subject.id)
    for subject_id, link in existing.items():
        if subject_id not in keep:
            db.delete(link)
    exam.admin_edited = True
    db.commit()
    db.refresh(exam)
    audit.record(admin.id, "catalog.exam.subjects", exam.code, {"subjects": codes})
    return _exam_out(db, exam, _question_counts(db, QuestionExamination.examination_id))


# ---- subjects and topics ----

@router.get("/subjects", response_model=list[SubjectAdmin])
def list_subjects(admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    subjects = db.scalars(select(Subject).order_by(Subject.display_order, Subject.id)).all()
    topics = db.scalars(select(Topic)).all()
    counts = _question_counts(db, Question.topic_id)
    totals = _question_counts(db, Question.subject_id)
    by_subject: dict[int, list[Topic]] = {}
    for t in topics:
        by_subject.setdefault(t.subject_id, []).append(t)
    return [SubjectAdmin(id=s.id, code=s.code, name=s.name, description=s.description,
                         question_count=totals.get(s.id, 0), topics=_tree(by_subject.get(s.id, []), counts))
            for s in subjects]


@router.post("/subjects", response_model=SubjectAdmin, status_code=201)
def create_subject(body: SubjectCreateIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                   audit: CsvAuditLog = Depends(get_audit_log)):
    if db.scalars(select(Subject).where(Subject.code == body.code)).first():
        raise HTTPException(409, detail="A subject with this code already exists.")
    order = (db.scalar(select(func.max(Subject.display_order))) or 0) + 1
    subject = Subject(code=body.code, name=body.name.strip(), description=body.description,
                      display_order=order, admin_edited=True)
    db.add(subject)
    db.commit()
    audit.record(admin.id, "catalog.subject.create", subject.code)
    return _subject_out(db, subject)


@router.patch("/subjects/{code}", response_model=SubjectAdmin)
def update_subject(code: str, body: SubjectUpdateIn, admin: UserRecord = Depends(require_admin),
                   db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    subject = _subject_or_404(db, code)
    changes = body.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(subject, key, value.strip() if isinstance(value, str) else value)
    subject.admin_edited = True
    db.commit()
    audit.record(admin.id, "catalog.subject.update", subject.code, changes)
    return _subject_out(db, subject)


@router.post("/subjects/{code}/topics", response_model=SubjectAdmin, status_code=201)
def create_topic(code: str, body: TopicCreateIn, admin: UserRecord = Depends(require_admin),
                 db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    subject = _subject_or_404(db, code)
    if body.parent_id is not None:
        parent = db.get(Topic, body.parent_id)
        if parent is None or parent.subject_id != subject.id or parent.parent_id is not None:
            raise HTTPException(422, detail="Subtopics go under a topic of the same subject (two levels only).")
    name = body.name.strip()
    siblings = db.scalars(select(Topic).where(Topic.subject_id == subject.id, Topic.parent_id == body.parent_id)
                          if body.parent_id is not None else
                          select(Topic).where(Topic.subject_id == subject.id, Topic.parent_id.is_(None))).all()
    if any(t.name.strip().lower() == name.lower() for t in siblings):
        raise HTTPException(409, detail="There is already a topic with this name here.")
    topic = Topic(subject_id=subject.id, parent_id=body.parent_id, name=name,
                  code=_topic_code(f"{subject.code}/{body.parent_id}/{name}"),
                  display_order=max((t.display_order for t in siblings), default=-1) + 1, admin_edited=True)
    db.add(topic)
    db.commit()
    audit.record(admin.id, "catalog.topic.create", topic.code, {"subject": subject.code, "name": name})
    return _subject_out(db, subject)


@router.patch("/topics/{topic_id}", response_model=SubjectAdmin)
def update_topic(topic_id: int, body: TopicUpdateIn, admin: UserRecord = Depends(require_admin),
                 db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, detail="Topic not found.")
    changes = body.model_dump(exclude_unset=True)
    if "name" in changes:
        topic.name = changes["name"].strip()
    if "display_order" in changes:
        topic.display_order = changes["display_order"]
    topic.admin_edited = True
    db.commit()
    audit.record(admin.id, "catalog.topic.update", topic.code, changes)
    return _subject_out(db, topic.subject)


@router.delete("/topics/{topic_id}", response_model=SubjectAdmin)
def delete_topic(topic_id: int, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                 audit: CsvAuditLog = Depends(get_audit_log)):
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, detail="Topic not found.")
    if db.scalar(select(func.count()).select_from(Topic).where(Topic.parent_id == topic.id)):
        raise HTTPException(409, detail="Delete or move its subtopics first.")
    used = db.scalar(select(func.count()).select_from(Question).where(Question.topic_id == topic.id))
    used += db.scalar(select(func.count()).select_from(MockTest).where(MockTest.topic_id == topic.id))
    if used:
        raise HTTPException(409, detail="Questions or tests use this topic: move them to another topic first.")
    subject = topic.subject
    db.delete(topic)
    db.commit()
    audit.record(admin.id, "catalog.topic.delete", topic.code, {"subject": subject.code, "name": topic.name})
    return _subject_out(db, subject)
