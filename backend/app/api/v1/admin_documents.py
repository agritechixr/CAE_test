"""Admin document library: private previous-year papers, answer keys and notes.

Files are kept in private storage (never in the public repo or the public
media folder) and are only served to admins. A question-paper PDF can be
turned into candidate questions for review (see app/questions/extract.py).
"""
import hashlib
import io
import re
import uuid
import zipfile
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response
from fastapi import UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import UserRecord
from app.auth.deps import get_audit_log, require_admin
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.models import Document, Examination, Question, Subject
from app.models.enums import DocumentKind
from app.questions import answer_key
from app.questions import extract as extractor
from app.schemas.questions import Candidate, CandidateOption, DocumentOut, DocumentUpdateIn, ExtractionOut
from app.storage import DocumentStorage, StorageError, from_settings

router = APIRouter(prefix="/admin/documents", tags=["admin: documents"])

MAX_DOCUMENT_BYTES = 50 * 1024 * 1024
PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def get_storage(settings: Settings = Depends(get_settings)) -> DocumentStorage:
    try:
        return from_settings(settings)
    except StorageError as exc:
        raise HTTPException(503, detail=str(exc)) from exc


def sniff(data: bytes) -> tuple[str, str]:
    """(content type, extension) from the file's bytes, not its name."""
    if data.startswith(b"%PDF-"):
        return PDF, "pdf"
    if data.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if "word/document.xml" in z.namelist():
                    return DOCX, "docx"
        except zipfile.BadZipFile:
            pass
    raise HTTPException(422, detail="Upload a PDF or a Word (.docx) file.")


def _page_count(data: bytes) -> int | None:
    try:
        import pymupdf
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            return doc.page_count
    except Exception:  # a damaged PDF can still be stored; extraction will explain the problem
        return None


def _slug(value: str | None, fallback: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "", (value or "").replace(" ", "_"))[:40] or fallback


def _exam(db: Session, code: str | None) -> Examination | None:
    if not code:
        return None
    exam = db.scalar(select(Examination).where(Examination.code == code.strip().upper()))
    if exam is None:
        raise HTTPException(422, detail=f"Unknown exam code {code!r}.")
    return exam


def _subject(db: Session, code: str | None) -> Subject | None:
    if not code:
        return None
    subject = db.scalar(select(Subject).where(Subject.code == code.strip().upper()))
    if subject is None:
        raise HTTPException(422, detail=f"Unknown subject code {code!r}.")
    return subject


def _out(db: Session, doc: Document, question_count: int | None = None) -> DocumentOut:
    if question_count is None:
        question_count = db.scalar(select(func.count()).where(Question.source_document_id == doc.id)) or 0
    exam_code = db.scalar(select(Examination.code).where(Examination.id == doc.examination_id)) \
        if doc.examination_id else None
    subject_code = db.scalar(select(Subject.code).where(Subject.id == doc.subject_id)) if doc.subject_id else None
    return DocumentOut(
        public_id=doc.public_id, title=doc.title, kind=doc.kind, exam_code=exam_code, subject_code=subject_code,
        year=doc.year, paper=doc.paper, notes=doc.notes, original_filename=doc.original_filename,
        content_type=doc.content_type, size_bytes=doc.size_bytes, page_count=doc.page_count,
        question_count=question_count, created_at=doc.created_at, last_extracted_at=doc.last_extracted_at,
    )


def _get(db: Session, public_id: uuid.UUID) -> Document:
    doc = db.scalar(select(Document).where(Document.public_id == public_id))
    if doc is None:
        raise HTTPException(404, detail="Document not found.")
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(
    kind: DocumentKind | None = None,
    exam: str | None = Query(None, max_length=40),
    year: int | None = None,
    q: str = Query("", max_length=200),
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = select(Document)
    if kind:
        query = query.where(Document.kind == kind)
    if exam:
        query = query.where(Document.examination_id.in_(
            select(Examination.id).where(Examination.code == exam.upper())))
    if year:
        query = query.where(Document.year == year)
    for word in q.split():
        escaped = word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.where(Document.title.ilike(f"%{escaped}%", escape="\\"))
    docs = db.scalars(query.order_by(Document.year.desc().nulls_last(), Document.created_at.desc())).all()
    counts = dict(db.execute(
        select(Question.source_document_id, func.count()).where(Question.source_document_id.in_([d.id for d in docs]))
        .group_by(Question.source_document_id)).all()) if docs else {}
    return [_out(db, d, counts.get(d.id, 0)) for d in docs]


@router.post("", response_model=DocumentOut, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form("", max_length=300),
    kind: DocumentKind = Form(DocumentKind.PYQ_PAPER),
    exam_code: str = Form("", max_length=40),
    subject_code: str = Form("", max_length=40),
    year: int | None = Form(None, ge=1980, le=2100),
    paper: str = Form("", max_length=100),
    notes: str = Form("", max_length=5000),
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    storage: DocumentStorage = Depends(get_storage),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    data = await file.read(MAX_DOCUMENT_BYTES + 1)
    if not data:
        raise HTTPException(422, detail="The file is empty.")
    if len(data) > MAX_DOCUMENT_BYTES:
        raise HTTPException(413, detail=f"Documents must be under {MAX_DOCUMENT_BYTES // (1024 * 1024)} MB.")
    content_type, ext = sniff(data)
    sha = hashlib.sha256(data).hexdigest()
    existing = db.scalar(select(Document).where(Document.sha256 == sha))
    if existing is not None:
        raise HTTPException(409, detail=f"This file is already in the library as “{existing.title}”.")

    exam, subject = _exam(db, exam_code), _subject(db, subject_code)
    original = (file.filename or f"document.{ext}").replace("\\", "/").rsplit("/", 1)[-1][:300]
    clean_title = title.strip() or original.rsplit(".", 1)[0]
    if len(clean_title) < 2:
        raise HTTPException(422, detail="Give the document a title.")

    key = "/".join([kind.value, _slug(exam.code if exam else None, "general"),
                    str(year) if year else "undated", f"{uuid.uuid4().hex}.{ext}"])
    try:
        key = storage.put(key, data, content_type)
    except StorageError as exc:
        raise HTTPException(502, detail=f"Could not store the file in {storage.name}: {exc}") from exc
    doc = Document(
        title=clean_title, kind=kind, examination_id=exam.id if exam else None,
        subject_id=subject.id if subject else None, year=year, paper=paper.strip() or None,
        notes=notes.strip() or None, original_filename=original, storage_key=key, content_type=content_type,
        size_bytes=len(data), sha256=sha, page_count=_page_count(data) if ext == "pdf" else None,
        uploaded_by_id=uuid.UUID(admin.id),
    )
    db.add(doc)
    try:
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(key)
        raise
    audit.record(admin.id, "document.upload", str(doc.public_id), {"title": doc.title, "kind": kind.value})
    return _out(db, doc, 0)


@router.get("/{public_id}", response_model=DocumentOut)
def get_document(public_id: uuid.UUID, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    return _out(db, _get(db, public_id))


@router.patch("/{public_id}", response_model=DocumentOut)
def update_document(
    public_id: uuid.UUID,
    body: DocumentUpdateIn,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    doc = _get(db, public_id)
    fields = body.model_fields_set
    if "title" in fields and body.title:
        doc.title = body.title.strip()
    if "kind" in fields and body.kind:
        doc.kind = body.kind
    if "exam_code" in fields:
        exam = _exam(db, body.exam_code)
        doc.examination_id = exam.id if exam else None
    if "subject_code" in fields:
        subject = _subject(db, body.subject_code)
        doc.subject_id = subject.id if subject else None
    if "year" in fields:
        doc.year = body.year
    if "paper" in fields:
        doc.paper = (body.paper or "").strip() or None
    if "notes" in fields:
        doc.notes = (body.notes or "").strip() or None
    db.commit()
    audit.record(admin.id, "document.edit", str(public_id), {"fields": sorted(fields)})
    return _out(db, doc)


@router.get("/{public_id}/file")
def download_document(
    public_id: uuid.UUID,
    download: bool = False,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    storage: DocumentStorage = Depends(get_storage),
):
    doc = _get(db, public_id)
    safe_name = re.sub(r'[^A-Za-z0-9._ -]', "_", doc.original_filename) or "document"
    disposition = "attachment" if download or doc.content_type != PDF else "inline"
    headers = {
        "content-disposition": f'{disposition}; filename="{safe_name}"',
        "cache-control": "private, no-store",
        "x-content-type-options": "nosniff",
        "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:",
    }
    try:
        path = storage.path(doc.storage_key)
        if path is not None:
            return FileResponse(path, media_type=doc.content_type, headers=headers)
        return Response(storage.read(doc.storage_key), media_type=doc.content_type, headers=headers)
    except StorageError as exc:
        raise HTTPException(404, detail=str(exc)) from exc


@router.delete("/{public_id}", status_code=204)
def delete_document(
    public_id: uuid.UUID,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    storage: DocumentStorage = Depends(get_storage),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    doc = _get(db, public_id)
    linked = db.scalar(select(func.count()).where(Question.source_document_id == doc.id)) or 0
    if linked:
        raise HTTPException(409, detail=f"{linked} questions were made from this document; "
                                        "it is kept as their source.")
    key, title = doc.storage_key, doc.title
    db.delete(doc)
    db.commit()
    try:
        storage.delete(key)
    except StorageError:
        pass  # the record is gone; a file left behind in storage can be removed by hand
    audit.record(admin.id, "document.delete", str(public_id), {"title": title})
    return Response(status_code=204)


class ExtractIn(BaseModel):
    """Optional answer key to match by question number: another uploaded PDF, or the key pasted as text."""
    key_document: uuid.UUID | None = None
    key_text: str | None = Field(default=None, max_length=50_000)


@router.post("/{public_id}/extract", response_model=ExtractionOut)
def extract_questions(
    public_id: uuid.UUID,
    body: ExtractIn | None = None,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
    storage: DocumentStorage = Depends(get_storage),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    """Read the PDF and return candidate questions. Nothing is saved: the admin reviews them first."""
    doc = _get(db, public_id)
    if doc.content_type != PDF:
        raise HTTPException(422, detail="Questions can only be extracted from PDF files.")
    try:
        result = extractor.extract(storage.read(doc.storage_key))
        key_text = (body.key_text or "") if body else ""
        if body and body.key_document:
            key_doc = _get(db, body.key_document)
            if key_doc.content_type != PDF:
                raise HTTPException(422, detail="The answer key must be a PDF, or paste it as text.")
            key_text += "\n" + extractor.document_text(storage.read(key_doc.storage_key))
    except (extractor.ExtractionError, StorageError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    if key_text.strip():
        key = answer_key.parse(key_text)
        if len(key) == 0:
            result.notes.insert(1, "No answers could be read from the answer key. Paste it as text, one "
                                   "\"number answer\" pair per line (e.g. 1 B).")
        else:
            applied = answer_key.apply(result.candidates, key)
            result.notes[1:1] = answer_key.summary(applied, key)
    doc.last_extracted_at = datetime.now(timezone.utc)
    if doc.page_count is None:
        doc.page_count = result.pages
    db.commit()
    audit.record(admin.id, "document.extract", str(public_id), {"candidates": len(result.candidates)})
    return ExtractionOut(
        document=_out(db, doc), pages=result.pages, notes=result.notes,
        candidates=[Candidate(number=c.number, page=c.page, question=c.question,
                              options=[CandidateOption(key=k, text=t) for k, t in c.options],
                              correct_answer=c.correct_answer, explanation=c.explanation, warnings=c.warnings)
                    for c in result.candidates],
    )
