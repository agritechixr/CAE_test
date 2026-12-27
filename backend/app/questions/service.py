"""Create, edit, review and publish questions. Every save keeps a revision snapshot."""
import uuid
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Document, Examination, Question, QuestionExamination, QuestionOption, QuestionRevision, Subject, Topic
from app.models.enums import QuestionSource, QuestionStatus, QuestionType
from app.questions.codes import next_code
from app.questions.nature import looks_numerical
from app.questions.validation import Checked, StemIndex, check, publish_problems
from app.schemas.questions import OptionOut, QuestionIn, QuestionOut, QuestionSummary

LOAD = (
    selectinload(Question.options),
    selectinload(Question.exam_links),
)


def _exam_codes(db: Session, question: Question) -> list[str]:
    ids = [link.examination_id for link in question.exam_links]
    if not ids:
        return []
    by_id = dict(db.execute(select(Examination.id, Examination.code).where(Examination.id.in_(ids))).all())
    return [by_id[i] for i in ids if i in by_id]


def summary(db: Session, q: Question, names: dict | None = None) -> QuestionSummary:
    names = names or _names(db, [q])
    return QuestionSummary(
        public_id=q.public_id, code=q.code, type=q.type, stem=q.stem, difficulty=q.difficulty,
        is_numerical=q.is_numerical, status=q.status,
        source=q.source, subject_id=q.subject_id, subject_name=names["subjects"].get(q.subject_id, "?"),
        topic_id=q.topic_id, topic_name=names["topics"].get(q.topic_id), exam_codes=_exam_codes(db, q),
        version=q.version, updated_at=q.updated_at, checked_at=q.checked_at,
    )


def _names(db: Session, questions: list[Question]) -> dict:
    subject_ids = {q.subject_id for q in questions}
    topic_ids = {q.topic_id for q in questions if q.topic_id}
    subjects = dict(db.execute(select(Subject.id, Subject.name).where(Subject.id.in_(subject_ids))).all())
    topics = dict(db.execute(select(Topic.id, Topic.name).where(Topic.id.in_(topic_ids))).all()) if topic_ids else {}
    return {"subjects": subjects, "topics": topics}


def to_out(db: Session, q: Question, warnings: list[str] | None = None) -> QuestionOut:
    pyq_code = db.get(Examination, q.pyq_examination_id).code if q.pyq_examination_id else None
    document = db.get(Document, q.source_document_id) if q.source_document_id else None
    return QuestionOut(
        **summary(db, q).model_dump(),
        options=[OptionOut(position=o.position, content=o.content, is_correct=o.is_correct) for o in q.options],
        nat_answer_min=q.nat_answer_min, nat_answer_max=q.nat_answer_max, nat_unit=q.nat_unit,
        solution=q.solution, default_marks=q.default_marks, pyq_exam_code=pyq_code, pyq_year=q.pyq_year,
        pyq_reference=q.pyq_reference, source_document_id=document.public_id if document else None,
        source_document_title=document.title if document else None, source_page=q.source_page,
        review_note=q.review_note, created_by_id=q.created_by_id,
        reviewed_by_id=q.reviewed_by_id, published_at=q.published_at, created_at=q.created_at,
        warnings=warnings or [],
    )


def snapshot(db: Session, q: Question) -> dict:
    """Everything needed to see exactly what a version said."""
    return {
        "code": q.code, "type": q.type.value, "stem": q.stem, "solution": q.solution, "difficulty": q.difficulty.value,
        "is_numerical": q.is_numerical,
        "status": q.status.value, "default_marks": str(q.default_marks),
        "options": [{"content": o.content, "is_correct": o.is_correct} for o in q.options],
        "option_notes": q.option_notes,
        "nat_answer_min": None if q.nat_answer_min is None else str(q.nat_answer_min),
        "nat_answer_max": None if q.nat_answer_max is None else str(q.nat_answer_max),
        "nat_unit": q.nat_unit, "subject_id": q.subject_id, "topic_id": q.topic_id,
        "exam_codes": _exam_codes(db, q), "source": q.source.value, "pyq_year": q.pyq_year,
        "pyq_reference": q.pyq_reference, "source_document_id": q.source_document_id, "source_page": q.source_page,
    }


def _record_revision(db: Session, q: Question, user_id: str, note: str | None) -> None:
    db.flush()
    db.refresh(q, ["options", "exam_links"])
    db.add(QuestionRevision(question_id=q.id, version=q.version, snapshot=snapshot(db, q),
                            change_note=note, changed_by_id=uuid.UUID(user_id)))


def _apply(q: Question, data: QuestionIn, checked: Checked) -> None:
    q.type = data.type
    q.stem = data.stem.strip()
    q.solution = data.solution
    q.difficulty = data.difficulty
    q.default_marks = data.default_marks
    q.subject_id = data.subject_id
    q.topic_id = checked.topic.id if checked.topic else None
    is_nat = data.type == QuestionType.NAT
    q.nat_answer_min = data.nat_answer_min if is_nat else None
    q.nat_answer_max = data.nat_answer_max if is_nat else None
    q.nat_unit = data.nat_unit if is_nat else None
    q.source = data.source
    is_pyq = data.source == QuestionSource.PREVIOUS_YEAR
    q.pyq_examination_id = checked.pyq_exam.id if is_pyq and checked.pyq_exam else None
    q.pyq_year = data.pyq_year if is_pyq else None
    q.pyq_reference = data.pyq_reference if is_pyq else None
    q.source_document_id = checked.document.id if checked.document else None
    q.source_page = data.source_page if checked.document else None

    new_options = [] if is_nat else [(o.content.strip(), o.is_correct) for o in data.options]
    if new_options != [(o.content, o.is_correct) for o in q.options]:
        q.option_notes = None  # the explanations were written for the old options or answer
    q.options.clear()
    q.exam_links.clear()
    if q.id is not None:
        # Remove the old rows before inserting the new ones (unique question/position).
        Session.object_session(q).flush()
    for pos, opt in enumerate([] if is_nat else data.options):
        q.options.append(QuestionOption(position=pos, content=opt.content.strip(), is_correct=opt.is_correct))
    for exam in checked.exams:
        q.exam_links.append(QuestionExamination(examination_id=exam.id))
    if is_nat:
        q.is_numerical = True
    elif data.is_numerical is not None:
        q.is_numerical = data.is_numerical
    else:
        q.is_numerical = looks_numerical(data.type, data.stem, [o.content for o in data.options])


def validation_error(checked: Checked) -> HTTPException:
    return HTTPException(422, detail=" ".join(checked.errors))


def create(db: Session, data: QuestionIn, user_id: str, *, note: str | None = None,
           index: StemIndex | None = None) -> tuple[Question, list[str]]:
    checked = check(db, data, index=index)
    if not checked.ok:
        raise validation_error(checked)
    code = data.code or next_code(db, checked.subject.code)
    q = Question(status=QuestionStatus.DRAFT, created_by_id=uuid.UUID(user_id), version=1, code=code)
    db.add(q)
    _apply(q, data, checked)
    _record_revision(db, q, user_id, note or data.change_note or "Created")
    return q, checked.warnings


def update(db: Session, q: Question, data: QuestionIn, user_id: str) -> tuple[Question, list[str]]:
    if q.status == QuestionStatus.ARCHIVED:
        raise HTTPException(409, detail="Restore this question before editing it.")
    checked = check(db, data, exclude_id=q.id)
    if not checked.ok:
        raise validation_error(checked)
    warnings = list(checked.warnings)
    if q.status == QuestionStatus.PUBLISHED:
        # A changed published question gets a second look before students see it again.
        q.status = QuestionStatus.IN_REVIEW
        q.published_at = None
        warnings.insert(0, "This question was published: it is back in review until it is published again.")
    _apply(q, data, checked)
    q.version += 1
    q.checked_at = q.checked_by_id = None  # changed: check it again
    _record_revision(db, q, user_id, data.change_note or "Edited")
    return q, warnings


TRANSITIONS = {
    # action: (allowed from, to)
    "submit": ({QuestionStatus.DRAFT}, QuestionStatus.IN_REVIEW),
    "publish": ({QuestionStatus.IN_REVIEW}, QuestionStatus.PUBLISHED),
    "reject": ({QuestionStatus.IN_REVIEW}, QuestionStatus.DRAFT),
    "archive": ({QuestionStatus.DRAFT, QuestionStatus.IN_REVIEW, QuestionStatus.PUBLISHED}, QuestionStatus.ARCHIVED),
    "restore": ({QuestionStatus.ARCHIVED}, QuestionStatus.DRAFT),
}


def change_status(q: Question, action: str, user_id: str, note: str | None) -> None:
    allowed, target = TRANSITIONS[action]
    if q.status not in allowed:
        raise HTTPException(409, detail=f"Cannot {action} a question that is {q.status.value.replace('_', ' ')}.")
    if action == "publish":
        problems = publish_problems(q)
        if problems:
            raise HTTPException(422, detail=" ".join(problems))
        q.published_at = datetime.now(UTC)
        q.reviewed_by_id = uuid.UUID(user_id)
        q.review_note = None
    if action == "reject":
        if not note:
            raise HTTPException(422, detail="Say what needs to change when sending a question back.")
        q.reviewed_by_id = uuid.UUID(user_id)
        q.review_note = note
    if action == "submit":
        q.review_note = None
    if action == "archive":
        q.published_at = None
    q.status = target


def get_or_404(db: Session, public_id: uuid.UUID) -> Question:
    q = db.scalars(select(Question).options(*LOAD).where(Question.public_id == public_id)).one_or_none()
    if q is None:
        raise HTTPException(404, detail="Question not found.")
    return q


def status_counts(db: Session) -> dict[str, int]:
    rows = db.execute(select(Question.status, func.count()).group_by(Question.status)).all()
    counts = {s.value: 0 for s in QuestionStatus}
    counts.update({status.value: n for status, n in rows})
    return counts
