"""Admin: build, check and publish mock tests."""
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import UserRecord
from app.auth.deps import get_audit_log, require_admin
from app.core.db import get_db
from app.models import Examination, ExamPattern, MarkingScheme, MockTest, MockTestSection
from app.models.enums import MockTestKind, PublishStatus
from app.mocktests import builder, demo as demos, review
from app.schemas.mocktests import (
    AdminTest, AdminTestReview, AdminTestSummary, FixIn, FixOut, GenerateIn, RemoveIn, RemoveOut, MarkingSchemeOut, PatternOut, SectionsIn, TestActionIn, TestDetailsIn,
)

router = APIRouter(prefix="/admin", tags=["admin: mock tests"])


@router.get("/tests", response_model=list[AdminTestSummary])
def list_tests(
    exam: str | None = Query(None, max_length=40),
    status: PublishStatus | None = None,
    kind: MockTestKind | None = None,
    admin: UserRecord = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = select(MockTest).options(selectinload(MockTest.sections).selectinload(MockTestSection.questions))
    if exam:
        query = query.where(MockTest.examination_id.in_(select(Examination.id).where(Examination.code == exam.upper())))
    if status:
        query = query.where(MockTest.status == status)
    if kind:
        query = query.where(MockTest.kind == kind)
    exams = {e.id: e for e in db.scalars(select(Examination))}
    tests = db.scalars(query.order_by(MockTest.updated_at.desc(), MockTest.id.desc())).all()
    return [builder.summary(db, t, exams[t.examination_id]) for t in tests]


@router.get("/marking-schemes", response_model=list[MarkingSchemeOut])
def list_schemes(admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    return [MarkingSchemeOut(code=m.code, name=m.name, rules=m.rules)
            for m in db.scalars(select(MarkingScheme).order_by(MarkingScheme.code))]


@router.get("/patterns", response_model=list[PatternOut])
def list_patterns(exam: str | None = Query(None, max_length=40), admin: UserRecord = Depends(require_admin),
                  db: Session = Depends(get_db)):
    query = select(ExamPattern, Examination.code, MarkingScheme.code).join(
        Examination, Examination.id == ExamPattern.examination_id).join(
        MarkingScheme, MarkingScheme.id == ExamPattern.marking_scheme_id).where(ExamPattern.is_active)
    if exam:
        query = query.where(Examination.code == exam.upper())
    return [PatternOut(id=p.id, exam_code=code, name=p.name, effective_from_year=p.effective_from_year,
                       duration_minutes=p.duration_minutes, total_questions=p.total_questions,
                       total_marks=p.total_marks, marking_scheme_code=scheme, is_verified=p.is_verified)
            for p, code, scheme in db.execute(query.order_by(Examination.code, ExamPattern.display_order))]


@router.post("/tests", response_model=AdminTest, status_code=201)
def create_test(body: TestDetailsIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                audit: CsvAuditLog = Depends(get_audit_log)):
    test = builder.create(db, body, admin.id)
    db.commit()
    audit.record(admin.id, "test.create", str(test.id), {"title": test.title})
    return builder.to_admin(db, test)


@router.post("/tests/generate", response_model=AdminTest, status_code=201)
def generate_test(body: GenerateIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                  audit: CsvAuditLog = Depends(get_audit_log)):
    test, warnings = builder.generate(db, body, admin.id)
    db.commit()
    audit.record(admin.id, "test.generate", str(test.id), {"title": test.title, "kind": test.kind.value})
    return builder.to_admin(db, test, warnings)


@router.get("/tests/{test_id}", response_model=AdminTest)
def get_test(test_id: int, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    return builder.to_admin(db, builder.get_test(db, test_id))


@router.put("/tests/{test_id}", response_model=AdminTest)
def update_test(test_id: int, body: TestDetailsIn, admin: UserRecord = Depends(require_admin),
                db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    test = builder.get_test(db, test_id)
    builder.update_details(db, test, body)
    db.commit()
    audit.record(admin.id, "test.edit", str(test_id))
    return builder.to_admin(db, test)


@router.put("/tests/{test_id}/sections", response_model=AdminTest)
def set_sections(test_id: int, body: SectionsIn, admin: UserRecord = Depends(require_admin),
                 db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    test = builder.get_test(db, test_id)
    warnings = builder.set_sections(db, test, body)
    db.commit()
    audit.record(admin.id, "test.sections", str(test_id),
                 {"questions": sum(len(s.questions) for s in body.sections)})
    return builder.to_admin(db, test, warnings)


@router.post("/tests/{test_id}/status", response_model=AdminTest)
def change_status(test_id: int, body: TestActionIn, admin: UserRecord = Depends(require_admin),
                  db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    test = builder.get_test(db, test_id)
    builder.change_status(db, test, body.action)
    db.commit()
    audit.record(admin.id, f"test.{body.action}", str(test_id))
    return builder.to_admin(db, test)


@router.post("/tests/{test_id}/demo", response_model=AdminTest)
def make_demo(test_id: int, size: int | None = Query(None, ge=1, le=100, description="Questions; default 20 (10 for topic tests)"),
              admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
              audit: CsvAuditLog = Depends(get_audit_log)):
    """Create or refresh the free demo of a published test. Returns the demo."""
    test = builder.get_test(db, test_id)
    if test.demo_of_id is not None:
        raise builder.bad("This is already a demo.", 409)
    if test.status != PublishStatus.PUBLISHED:
        raise builder.bad("Publish the test before making its demo.", 409)
    demo = demos.make_demo(db, test, size)
    if demo is None:
        raise builder.bad("The test has no more questions than a demo would; it needs no demo.")
    db.commit()
    audit.record(admin.id, "test.demo", str(test_id), {"demo_id": demo.id})
    return builder.to_admin(db, demo)


@router.delete("/tests/{test_id}", status_code=204)
def delete_test(test_id: int, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                audit: CsvAuditLog = Depends(get_audit_log)):
    test = builder.get_test(db, test_id)
    title = test.title
    builder.delete(db, test)
    db.commit()
    audit.record(admin.id, "test.delete", str(test_id), {"title": title})
    return Response(status_code=204)


# ---------------- review: every question with its answer, how students did, and fixes ----------------

@router.get("/tests/{test_id}/review", response_model=AdminTestReview)
def review_test(test_id: int, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    return review.build(db, builder.get_test(db, test_id))


@router.post("/tests/{test_id}/questions/{mq_id}/fix", response_model=FixOut)
def fix_question(test_id: int, mq_id: int, body: FixIn, admin: UserRecord = Depends(require_admin),
                 db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    """Correct the question (text, options, answer, solution) everywhere it is used, and re-mark attempts."""
    test = builder.get_test(db, test_id)
    mq = review.get_item(db, test, mq_id)
    result = review.fix(db, test, mq, body, admin.id)
    audit.record(admin.id, "test.question_fix", str(test_id),
                 {"mq": mq_id, "tests": len(result["tests_updated"]), "attempts": result["attempts_remarked"]})
    return FixOut(**result)


@router.post("/tests/{test_id}/questions/{mq_id}/remove", response_model=RemoveOut)
def remove_question(test_id: int, mq_id: int, body: RemoveIn, admin: UserRecord = Depends(require_admin),
                    db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    """Drop a faulty question from the test, give it as a bonus, or restore it; finished attempts are re-marked."""
    test = builder.get_test(db, test_id)
    mq = review.get_item(db, test, mq_id)
    result = review.remove(db, test, mq, body.mode, body.note, admin.id)
    audit.record(admin.id, f"test.question_{body.mode}", str(test_id), {"mq": mq_id, **result})
    return RemoveOut(**result)
