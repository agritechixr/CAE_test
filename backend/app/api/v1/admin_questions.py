"""Admin question bank: list, create, edit, review/publish, revisions, images, import."""
import re
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import UserRecord
from app.auth.deps import get_audit_log, require_admin
from app.core import clock
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.models import Examination, Question, QuestionExamination, QuestionMedia, QuestionRevision, Topic
from app.models.enums import Difficulty, QuestionSource, QuestionStatus, QuestionType
from app.mocktests import review
from app.questions import importer, media, service
from app.schemas.mocktests import FixIn, FixOut
from app.schemas.questions import (
    ImportResult,
    ImportRowError,
    MediaOut,
    QuestionIn,
    QuestionOut,
    QuestionPage,
    RevisionOut,
    StatusChangeIn,
)

router = APIRouter(prefix="/admin", tags=["admin: questions"])
# Question codes: AG-FARMMACH-0001 (made on the site), ICPGAG22-Q05, F1FM-Q001; a prefix such as "F1FM-"
# lists a set.
CODE = re.compile(r"^(AG-[A-Z0-9-]*|[A-Z][A-Z0-9]{2,}-(Q\d*)?)$", re.IGNORECASE)


@router.get("/questions", response_model=QuestionPage)
def list_questions(
    status: QuestionStatus | None = None,
    type: QuestionType | None = None,
    difficulty: Difficulty | None = None,
    source: QuestionSource | None = None,
    numerical: bool | None = Query(None, description="true: numerical (calculation) questions; false: theory"),
    subject_id: int | None = None,
    topic_id: int | None = Query(None, description="A topic includes its subtopics"),
    exam: str | None = Query(None, max_length=40, description="Tagged for this exam, or its previous-year question"),
    q: str = Query("", max_length=200, description="Words in the question text, or a question code"),
    checked: bool | None = Query(None, description="true: checked by an admin; false: not yet checked"),
    sort: str = Query("updated", pattern="^(updated|code)$", description="updated: newest first; code: A to Z"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = select(Question)
    if status:
        query = query.where(Question.status == status)
    if type:
        query = query.where(Question.type == type)
    if difficulty:
        query = query.where(Question.difficulty == difficulty)
    if source:
        query = query.where(Question.source == source)
    if numerical is not None:
        query = query.where(Question.is_numerical.is_(numerical))
    if subject_id:
        query = query.where(Question.subject_id == subject_id)
    if topic_id:
        sub_ids = select(Topic.id).where(Topic.parent_id == topic_id)
        query = query.where(or_(Question.topic_id == topic_id, Question.topic_id.in_(sub_ids)))
    if exam:
        exam_ids = select(Examination.id).where(Examination.code == exam.upper())
        linked = select(QuestionExamination.question_id).where(QuestionExamination.examination_id.in_(exam_ids))
        # Tagged for the exam, or one of its previous-year questions (e.g. ICAR PG Agronomy papers).
        query = query.where(or_(Question.id.in_(linked), Question.pyq_examination_id.in_(exam_ids)))
    if CODE.match(q.strip()):  # a question code, e.g. AG-000123, ICPGAG22-Q05 or F1FM
        query = query.where(Question.code.ilike(f"{q.strip()}%"))
        q = ""
    for word in q.split():
        escaped = word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.where(Question.stem.ilike(f"%{escaped}%", escape="\\"))

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    done = db.scalar(select(func.count()).select_from(query.where(Question.checked_at.is_not(None)).subquery()))
    if checked is not None:
        query = query.where(Question.checked_at.is_not(None) if checked else Question.checked_at.is_(None))
        total_shown = db.scalar(select(func.count()).select_from(query.subquery()))
    else:
        total_shown = total
    order = (Question.code, Question.id) if sort == "code" else (Question.updated_at.desc(), Question.id.desc())
    rows = db.scalars(
        query.options(*service.LOAD).order_by(*order)
        .offset((page - 1) * page_size).limit(page_size)
    ).all()
    names = service._names(db, rows) if rows else {"subjects": {}, "topics": {}}
    return QuestionPage(
        items=[service.summary(db, r, names) for r in rows], total=total_shown, page=page, page_size=page_size,
        status_counts=service.status_counts(db), checked=done, matching=total,
    )


@router.post("/questions", response_model=QuestionOut, status_code=201)
def create_question(
    body: QuestionIn,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    question, warnings = service.create(db, body, admin.id)
    db.commit()
    audit.record(admin.id, "question.create", str(question.public_id))
    return service.to_out(db, service.get_or_404(db, question.public_id), warnings)


@router.get("/questions/{public_id}", response_model=QuestionOut)
def get_question(public_id: uuid.UUID, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    return service.to_out(db, service.get_or_404(db, public_id))


@router.put("/questions/{public_id}", response_model=QuestionOut)
def update_question(
    public_id: uuid.UUID,
    body: QuestionIn,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    question = service.get_or_404(db, public_id)
    question, warnings = service.update(db, question, body, admin.id)
    db.commit()
    audit.record(admin.id, "question.edit", str(public_id), {"version": question.version})
    return service.to_out(db, service.get_or_404(db, public_id), warnings)


@router.post("/questions/{public_id}/status", response_model=QuestionOut)
def change_status(
    public_id: uuid.UUID,
    body: StatusChangeIn,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    question = service.get_or_404(db, public_id)
    service.change_status(question, body.action, admin.id, body.note)
    db.commit()
    audit.record(admin.id, f"question.{body.action}", str(public_id), {"note": body.note} if body.note else None)
    return service.to_out(db, service.get_or_404(db, public_id))


class CheckIn(BaseModel):
    checked: bool = True


@router.post("/questions/{public_id}/check", response_model=QuestionOut)
def check_question(
    public_id: uuid.UUID,
    body: CheckIn,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    """Mark a question as checked by an admin (answer, options and solution are right), or undo that."""
    question = service.get_or_404(db, public_id)
    question.checked_at, question.checked_by_id = (clock.now(), uuid.UUID(admin.id)) if body.checked else (None, None)
    db.commit()
    audit.record(admin.id, "question.check" if body.checked else "question.uncheck", str(public_id))
    return service.to_out(db, service.get_or_404(db, public_id))


@router.post("/questions/{public_id}/fix", response_model=FixOut)
def fix_question(
    public_id: uuid.UUID,
    body: FixIn,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    """Correct a question from the Check questions screen: the bank question is changed (and published
    again if it was published), copied into every test that uses it, their attempts are re-marked, and
    the question counts as checked."""
    question = service.get_or_404(db, public_id)
    result = review.fix_question(db, question, body, admin.id, mark_checked=True)
    audit.record(admin.id, "question.fix", str(public_id),
                 {"tests": len(result["tests_updated"]), "remarked": result["attempts_remarked"]})
    return result


@router.get("/questions/{public_id}/revisions", response_model=list[RevisionOut])
def list_revisions(public_id: uuid.UUID, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    question = service.get_or_404(db, public_id)
    revisions = db.scalars(select(QuestionRevision).where(QuestionRevision.question_id == question.id)
                           .order_by(QuestionRevision.version.desc())).all()
    return [RevisionOut(version=r.version, change_note=r.change_note, changed_by_id=r.changed_by_id,
                        created_at=r.created_at, snapshot=r.snapshot) for r in revisions]


# ---- images ----

@router.post("/media", response_model=MediaOut, status_code=201)
async def upload_image(
    file: UploadFile = File(...),
    alt: str = Query("", max_length=300, description="Short description of the image"),
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    data = await file.read(media.MAX_IMAGE_BYTES + 1)
    try:
        key, content_type = media.save(settings.media_dir, data)
    except media.MediaError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    db.add(QuestionMedia(storage_key=key, content_type=content_type, size_bytes=len(data),
                         alt_text=alt or None, uploaded_by_id=uuid.UUID(admin.id)))
    db.commit()
    url = f"/api/v1/media/{key}"
    label = alt.replace("[", "").replace("]", "") or "diagram"
    return MediaOut(url=url, content_type=content_type, size_bytes=len(data), markdown=f"![{label}]({url})")


# ---- import ----

@router.get("/questions-import/template.csv")
def import_template(admin: UserRecord = Depends(require_admin)):
    return Response(
        importer.template_csv(), media_type="text/csv; charset=utf-8",
        headers={"content-disposition": 'attachment; filename="question_import_template.csv"'},
    )


@router.post("/questions-import", response_model=ImportResult)
async def import_questions(
    file: UploadFile = File(...),
    dry_run: bool = Query(True, description="Only check the file; create nothing"),
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    name = file.filename or "upload"
    data = await file.read(importer.MAX_BYTES + 1)
    try:
        rows = importer.read_rows(name, data)
    except importer.ImportFileError as exc:
        raise HTTPException(422, detail=str(exc)) from exc

    is_json = name.lower().endswith(".json")
    return _run_import(db, admin, audit, name, rows, dry_run=dry_run, is_json=is_json)


class JsonImportIn(BaseModel):
    file_name: str = Field(default="questions.json", max_length=300)
    questions: list[dict] = Field(min_length=1, max_length=importer.MAX_ROWS)


@router.post("/questions-import/json", response_model=ImportResult)
def import_questions_json(
    body: JsonImportIn,
    dry_run: bool = Query(True, description="Only check; create nothing"),
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    """Questions in the JSON exchange format (used by the document extractor's review screen)."""
    return _run_import(db, admin, audit, body.file_name, importer.json_to_rows(body.questions),
                       dry_run=dry_run, is_json=True)


def _run_import(db: Session, admin: UserRecord, audit: CsvAuditLog, name: str, rows: list[dict],
                *, dry_run: bool, is_json: bool) -> ImportResult:
    label = "question" if is_json else "row"
    results, index = importer.check_file(db, rows, first=1 if is_json else 2, label=label)
    errors = [ImportRowError(row=r.row, messages=r.errors) for r in results if r.errors]
    warnings = [ImportRowError(row=r.row, messages=r.warnings) for r in results if r.warnings]
    result = ImportResult(file_name=name, rows=len(results), valid=len(results) - len(errors), errors=errors,
                          warnings=warnings, created=0, dry_run=dry_run)
    if dry_run or errors or not results:
        return result

    for r in results:
        service.create(db, r.question, admin.id, note=f"Imported from {name}, {label} {r.row}", index=index)
    db.commit()
    audit.record(admin.id, "question.import", name, {"created": len(results)})
    result.created = len(results)
    return result
