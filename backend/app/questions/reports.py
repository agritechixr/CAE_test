"""Question reports: students flag a question; admins check, reply, fix and push the fix to tests.

Published tests serve a frozen copy (snapshot) of each question, so correcting the question in
the bank does not change them. `apply_to_tests` copies the corrected question into every
published test that uses it and marks the finished attempts again, so a wrong answer key stops
costing students marks. It refuses when the question type or the number of options changed:
students' saved choices are option positions, which would then point at different options.
"""
import uuid

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.models import Attempt, MockTest, MockTestQuestion, Question, QuestionReport, Subject, Topic
from app.models.enums import PublishStatus, ReportReason, ReportStatus
from app.mocktests import builder, engine

COMMENT_REQUIRED = {ReportReason.OTHER}


def report(db: Session, *, user_id: str, attempt: Attempt, mq_id: int, reason: ReportReason,
           comment: str | None) -> tuple[QuestionReport, MockTestQuestion]:
    """Create the student's report on a question of their attempt, or update their earlier one."""
    mq = db.get(MockTestQuestion, mq_id)
    if mq is None or mq.mock_test_id != attempt.mock_test_id:
        raise HTTPException(404, detail="Question not found in this test.")
    comment = (comment or "").strip() or None
    if reason in COMMENT_REQUIRED and not comment:
        raise HTTPException(422, detail="Please say what is wrong in the comment.")
    number = number_in_test(db, mq)
    row = db.scalar(select(QuestionReport).where(QuestionReport.question_id == mq.question_id,
                                                 QuestionReport.user_id == uuid.UUID(user_id)))
    if row is None:
        row = QuestionReport(question_id=mq.question_id, user_id=uuid.UUID(user_id), reason=reason)
        db.add(row)
    row.mock_test_id, row.attempt_id, row.question_number = attempt.mock_test_id, attempt.id, number
    row.reason, row.comment = reason, comment
    row.status, row.admin_reply, row.resolved_at, row.resolved_by = ReportStatus.OPEN, None, None, None
    db.commit()
    db.refresh(row)
    return row, mq


def number_in_test(db: Session, mq: MockTestQuestion) -> int | None:
    test = engine.load_test(db, mq.mock_test_id)
    for number, (_index, _section, item) in enumerate(engine.items(test), start=1):
        if item.id == mq.id:
            return number
    return None


def mine_for_attempt(db: Session, user_id: str, attempt: Attempt) -> dict[int, QuestionReport]:
    """The student's reports on this attempt's questions, by mock_test_question id."""
    by_question = dict(db.execute(select(MockTestQuestion.question_id, MockTestQuestion.id)
                                  .where(MockTestQuestion.mock_test_id == attempt.mock_test_id)).all())
    if not by_question:
        return {}
    rows = db.scalars(select(QuestionReport).where(QuestionReport.user_id == uuid.UUID(user_id),
                                                   QuestionReport.question_id.in_(by_question)))
    return {by_question[r.question_id]: r for r in rows}


def counts(db: Session) -> dict[str, int]:
    rows = db.execute(select(QuestionReport.status, func.count()).group_by(QuestionReport.status)).all()
    out = {s.value: 0 for s in ReportStatus}
    out.update({s.value: n for s, n in rows})
    return out


def resolve(db: Session, row: QuestionReport, *, status: ReportStatus, reply: str | None, admin_id: str) -> None:
    row.status = status
    row.admin_reply = (reply or "").strip() or None
    if status == ReportStatus.OPEN:
        row.resolved_at = row.resolved_by = None
    else:
        row.resolved_at, row.resolved_by = clock.now(), uuid.UUID(admin_id)
    db.commit()


def resolve_all_open(db: Session, question_id: int, *, status: ReportStatus, reply: str | None, admin_id: str) -> int:
    rows = list(db.scalars(select(QuestionReport).where(QuestionReport.question_id == question_id,
                                                        QuestionReport.status == ReportStatus.OPEN)))
    for row in rows:
        row.status, row.admin_reply = status, (reply or "").strip() or None
        row.resolved_at, row.resolved_by = clock.now(), uuid.UUID(admin_id)
    db.commit()
    return len(rows)


def apply_to_tests(db: Session, question: Question) -> dict:
    """Copy the bank question into the published tests that use it and re-mark their finished attempts."""
    question = db.scalar(select(Question).options(selectinload(Question.options)).where(Question.id == question.id))
    names = {
        "subjects": dict(db.execute(select(Subject.id, Subject.name).where(Subject.id == question.subject_id)).all()),
        "topics": dict(db.execute(select(Topic.id, Topic.name).where(Topic.id == question.topic_id)).all())
        if question.topic_id else {},
    }
    fresh = builder._snapshot(question, names)
    rows = list(db.execute(
        select(MockTestQuestion, MockTest).join(MockTest, MockTest.id == MockTestQuestion.mock_test_id)
        .where(MockTestQuestion.question_id == question.id, MockTestQuestion.snapshot.is_not(None),
               MockTest.status != PublishStatus.DRAFT)).all())
    updated, skipped, test_ids = [], [], set()
    for mq, test in rows:
        old = mq.snapshot or {}
        if old.get("type") != fresh["type"] or len(old.get("options") or []) != len(fresh["options"]):
            skipped.append(test.title)
            continue
        if {k: v for k, v in old.items() if k != "version"} == {k: v for k, v in fresh.items() if k != "version"}:
            continue
        mq.snapshot = fresh
        updated.append(test.title)
        test_ids.add(test.id)
    db.flush()
    remarked = 0
    if test_ids:
        db.expire_all()
        for attempt in db.scalars(select(Attempt).where(Attempt.mock_test_id.in_(test_ids),
                                                        Attempt.status.in_(engine.FINISHED))):
            engine.evaluate(db, attempt)
            remarked += 1
    db.commit()
    return {"tests_updated": updated, "tests_skipped": skipped, "attempts_remarked": remarked}
