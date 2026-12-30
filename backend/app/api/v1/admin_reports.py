"""Admin: students' reports on questions; reply, close, and push a corrected question to tests."""
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore, UserRecord
from app.auth.deps import get_audit_log, get_user_store, require_admin
from app.core.db import get_db
from app.models import MockTest, Question, QuestionReport
from app.models.enums import QuestionStatus, ReportReason, ReportStatus
from app.questions import reports
from app.schemas.reports import AdminReport, ApplyOut, ReportPage, ResolveIn, ResolveQuestionIn

router = APIRouter(prefix="/admin", tags=["admin: question reports"])


def _rows(db: Session, users: CsvUserStore, rows: list[QuestionReport]) -> list[AdminReport]:
    if not rows:
        return []
    qids = {r.question_id for r in rows}
    questions = {q.id: q for q in db.scalars(select(Question).where(Question.id.in_(qids)))}
    tests = dict(db.execute(select(MockTest.id, MockTest.title)
                            .where(MockTest.id.in_({r.mock_test_id for r in rows if r.mock_test_id}))).all())
    per_question = dict(db.execute(select(QuestionReport.question_id, func.count())
                                   .where(QuestionReport.question_id.in_(qids))
                                   .group_by(QuestionReport.question_id)).all())
    out = []
    for r in rows:
        q = questions[r.question_id]
        user = users.get(str(r.user_id))
        out.append(AdminReport(
            id=r.id, question_public_id=q.public_id, question_code=q.code, question_stem=q.stem[:300],
            test_title=tests.get(r.mock_test_id), question_number=r.question_number, reason=r.reason,
            comment=r.comment, status=r.status, admin_reply=r.admin_reply,
            reporter_name=user.name if user else None, created_at=r.created_at, resolved_at=r.resolved_at,
            reports_on_question=per_question.get(r.question_id, 1)))
    return out


@router.get("/reports", response_model=ReportPage)
def list_reports(status: ReportStatus | Literal["reviewed"] | None = ReportStatus.OPEN, reason: ReportReason | None = None,
                 page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200),
                 admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                 users: CsvUserStore = Depends(get_user_store)):
    """Open reports by default. "reviewed": every closed one (fixed or no change needed), last closed first."""
    query = select(QuestionReport)
    newest = [QuestionReport.created_at.desc(), QuestionReport.id.desc()]
    if status == "reviewed":
        query = query.where(QuestionReport.status != ReportStatus.OPEN)
        newest.insert(0, QuestionReport.resolved_at.desc())
    elif status is not None:
        query = query.where(QuestionReport.status == status)
    if reason is not None:
        query = query.where(QuestionReport.reason == reason)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = list(db.scalars(query.order_by(*newest)
                           .offset((page - 1) * page_size).limit(page_size)))
    return ReportPage(items=_rows(db, users, rows), total=total or 0, counts=reports.counts(db))


def _question(db: Session, public_id: uuid.UUID) -> Question:
    q = db.scalar(select(Question).where(Question.public_id == public_id))
    if q is None:
        raise HTTPException(404, detail="Question not found.")
    return q


@router.get("/questions/{public_id}/reports", response_model=list[AdminReport])
def question_reports(public_id: uuid.UUID, admin: UserRecord = Depends(require_admin),
                     db: Session = Depends(get_db), users: CsvUserStore = Depends(get_user_store)):
    q = _question(db, public_id)
    rows = list(db.scalars(select(QuestionReport).where(QuestionReport.question_id == q.id)
                           .order_by(QuestionReport.created_at.desc())))
    return _rows(db, users, rows)


@router.patch("/reports/{report_id}", response_model=AdminReport)
def resolve_report(report_id: int, body: ResolveIn, admin: UserRecord = Depends(require_admin),
                   db: Session = Depends(get_db), users: CsvUserStore = Depends(get_user_store),
                   audit: CsvAuditLog = Depends(get_audit_log)):
    row = db.get(QuestionReport, report_id)
    if row is None:
        raise HTTPException(404, detail="Report not found.")
    reports.resolve(db, row, status=body.status, reply=body.admin_reply, admin_id=admin.id)
    audit.record(admin.id, "report.resolve", str(row.id), {"status": body.status.value})
    return _rows(db, users, [row])[0]


@router.post("/questions/{public_id}/apply-to-tests", response_model=ApplyOut)
def apply_to_tests(public_id: uuid.UUID, body: ResolveQuestionIn | None = None,
                   admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                   audit: CsvAuditLog = Depends(get_audit_log)):
    """Copy the corrected question into published tests, re-mark attempts, and close its open reports."""
    q = _question(db, public_id)
    if q.status != QuestionStatus.PUBLISHED:
        raise HTTPException(409, detail="Publish the corrected question first (edits go back to review).")
    result = reports.apply_to_tests(db, q)
    body = body or ResolveQuestionIn()
    closed = reports.resolve_all_open(db, q.id, status=body.status, reply=body.admin_reply, admin_id=admin.id)
    audit.record(admin.id, "question.apply_to_tests", q.code,
                 {"tests": len(result["tests_updated"]), "attempts": result["attempts_remarked"]})
    return ApplyOut(**result, reports_closed=closed)
