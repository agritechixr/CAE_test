"""Admin review of one test: every question with its answer, how students did on it and their reports.

From here an admin corrects a question (the fix goes into the question bank, is published again and
is copied into every published test that uses it, which re-marks finished attempts), or takes a
faulty question out of a test that students have already taken:

  * drop:  the question leaves the paper and the marking (scores and maximums shrink);
  * bonus: the question stays, and everyone gets its full marks;
  * restore: undo either.

In a draft test nobody has seen the paper yet, so "drop" simply removes the question.
"""
import uuid
from collections import defaultdict
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.models import (
    Attempt, AttemptResponse, Document, Examination, MockTest, MockTestQuestion, Question,
    QuestionReport,
)
from app.models.enums import AttemptStatus, PublishStatus, QuestionStatus, QuestionType, ReportStatus
from app.mocktests import builder, engine
from app.questions import reports, service
from app.questions.service import _exam_codes
from app.schemas.mocktests import (
    FixIn, ReviewOption, ReviewQuestion, ReviewReport, ReviewStats, AdminTestReview,
)
from app.schemas.questions import OptionIn, QuestionIn

MODES = {"drop": engine.DROP, "bonus": engine.BONUS, "restore": None}
REPORTS_SHOWN = 5


def _answered(selected, nat) -> bool:
    return bool(selected) or nat is not None


def _penalty(mq: MockTestQuestion, snap: dict, rules: dict) -> Decimal:
    if mq.snapshot is None:  # draft test: work it out from the bank question
        mq = MockTestQuestion(marks=mq.marks, negative_marks_override=mq.negative_marks_override, snapshot=snap)
    return engine.penalty(mq, rules)


def build(db: Session, test: MockTest) -> AdminTestReview:
    exam = db.get(Examination, test.examination_id)
    rows = engine.all_items(test)
    ids = [mq.question_id for _, _, mq in rows]
    bank = {q.id: q for q in db.scalars(select(Question).options(selectinload(Question.options))
                                        .where(Question.id.in_(ids)))} if ids else {}
    names = service._names(db, list(bank.values())) if bank else {"subjects": {}, "topics": {}}
    marking = engine.marking(db, test)

    # how students did, question by question (finished attempts only)
    per_q: dict[int, dict[str, int]] = defaultdict(lambda: {"answered": 0, "correct": 0})
    finished = (Attempt.mock_test_id == test.id, Attempt.status.in_(engine.FINISHED))
    for mq_id, selected, nat, ok in db.execute(
            select(AttemptResponse.mock_test_question_id, AttemptResponse.selected_positions,
                   AttemptResponse.nat_value, AttemptResponse.is_correct)
            .join(Attempt, Attempt.id == AttemptResponse.attempt_id).where(*finished)):
        if _answered(selected, nat) and ok is not None:  # None: the "not attempted" choice
            per_q[mq_id]["answered"] += 1
            per_q[mq_id]["correct"] += 1 if ok else 0

    open_reports: dict[int, list[QuestionReport]] = defaultdict(list)
    all_reports: dict[int, int] = defaultdict(int)
    if ids:
        for r in db.scalars(select(QuestionReport).where(QuestionReport.question_id.in_(ids))
                            .order_by(QuestionReport.created_at.desc())):
            all_reports[r.question_id] += 1
            if r.status == ReportStatus.OPEN:
                open_reports[r.question_id].append(r)

    questions = []
    number = 0
    for si, section, mq in rows:
        q = bank[mq.question_id]
        live = builder._snapshot(q, names)
        snap = mq.snapshot or live
        if mq.removal != engine.DROP:
            number += 1
        counts = per_q.get(mq.id, {"answered": 0, "correct": 0})
        stale = mq.snapshot is not None and (
            {k: v for k, v in mq.snapshot.items() if k != "version"} != {k: v for k, v in live.items() if k != "version"})
        questions.append(ReviewQuestion(
            id=mq.id, number=number if mq.removal != engine.DROP else None, section_index=si, section=section.name,
            question_public_id=q.public_id, code=q.code, bank_status=q.status.value, bank_version=q.version,
            type=QuestionType(snap["type"]), stem=snap["stem"],
            options=[ReviewOption(position=i, content=o["content"], is_correct=o["is_correct"])
                     for i, o in enumerate(snap["options"])],
            nat_answer_min=snap.get("nat_min"), nat_answer_max=snap.get("nat_max"), nat_unit=snap.get("nat_unit"),
            solution=snap.get("solution"), subject=snap.get("subject_name") or "", topic=snap.get("topic_name"),
            marks=mq.marks, negative_marks=_penalty(mq, snap, marking[section.marking_scheme_id]),
            removal=mq.removal, removed_note=mq.removed_note, removed_at=mq.removed_at,
            answered=counts["answered"], correct=counts["correct"],
            correct_rate=round(counts["correct"] * 100 / counts["answered"], 1) if counts["answered"] else None,
            open_reports=len(open_reports.get(q.id, [])), total_reports=all_reports.get(q.id, 0),
            reports=[ReviewReport(id=r.id, reason=r.reason.value, comment=r.comment, created_at=r.created_at)
                     for r in open_reports.get(q.id, [])[:REPORTS_SHOWN]],
            bank_differs=stale))

    agg = db.execute(select(func.count(), func.count(func.distinct(Attempt.user_id)), func.avg(Attempt.score),
                            func.max(Attempt.score)).where(*finished)).one()
    running = db.scalar(select(func.count()).select_from(Attempt).where(
        Attempt.mock_test_id == test.id, Attempt.status == AttemptStatus.IN_PROGRESS)) or 0
    live_items = [mq for _, _, mq in engine.items(test)]
    stats = ReviewStats(
        finished_attempts=agg[0] or 0, students=agg[1] or 0, in_progress=running,
        average_score=round(Decimal(agg[2]), 2) if agg[2] is not None else None, highest_score=agg[3],
        max_score=sum((mq.marks for mq in live_items), Decimal(0)),
        questions=len(live_items), dropped=sum(1 for _, _, mq in rows if mq.removal == engine.DROP),
        bonus=sum(1 for mq in live_items if mq.removal == engine.BONUS),
        open_reports=sum(len(v) for v in open_reports.values()))
    return AdminTestReview(
        id=test.id, slug=test.slug, title=test.title, exam_code=exam.code, exam_name=exam.short_name,
        kind=test.kind, status=test.status, is_free=test.is_free, duration_minutes=test.duration_minutes,
        release_at=test.release_at, answer_key_release_at=test.answer_key_release_at,
        published_at=test.published_at, created_at=test.created_at, updated_at=test.updated_at,
        open_now=engine.is_open(test), answers_released=engine.answers_released(test),
        sections=[s.name for s in test.sections], stats=stats, questions=questions)


def get_item(db: Session, test: MockTest, mq_id: int) -> MockTestQuestion:
    mq = db.get(MockTestQuestion, mq_id)
    if mq is None or mq.mock_test_id != test.id:
        raise HTTPException(404, detail="That question is not in this test.")
    return mq


def _question_in(db: Session, q: Question, body: FixIn) -> QuestionIn:
    pyq = db.get(Examination, q.pyq_examination_id).code if q.pyq_examination_id else None
    document = db.get(Document, q.source_document_id) if q.source_document_id else None
    options = sorted(q.options, key=lambda o: o.position)
    if body.options is not None:
        if q.type != QuestionType.NAT and len(body.options) != len(options):
            raise HTTPException(422, detail="Keep the same number of options: students' answers are stored by "
                                            "option position. Drop the question instead if it needs a different set.")
        new_options = [OptionIn(content=o.content, is_correct=o.is_correct) for o in body.options]
    else:
        new_options = [OptionIn(content=o.content, is_correct=o.is_correct) for o in options]
    return QuestionIn(
        type=q.type, stem=body.stem if body.stem is not None else q.stem, options=new_options,
        nat_answer_min=body.nat_answer_min if body.nat_answer_min is not None else q.nat_answer_min,
        nat_answer_max=body.nat_answer_max if body.nat_answer_max is not None else q.nat_answer_max,
        nat_unit=q.nat_unit,
        solution=(body.solution.strip() or None) if body.solution is not None else q.solution,
        difficulty=q.difficulty, default_marks=q.default_marks, is_numerical=q.is_numerical,
        subject_id=q.subject_id, topic_id=q.topic_id, exam_codes=_exam_codes(db, q), source=q.source,
        pyq_exam_code=pyq, pyq_year=q.pyq_year, pyq_reference=q.pyq_reference, code=q.code,
        source_document_id=document.public_id if document else None, source_page=q.source_page,
        change_note=body.change_note or "Corrected from the test review")


def fix(db: Session, test: MockTest, mq: MockTestQuestion, body: FixIn, admin_id: str) -> dict:
    """Correct a test's question in the bank, publish it again and copy it into the tests that use it."""
    q = db.scalar(select(Question).options(*service.LOAD).where(Question.id == mq.question_id))
    return fix_question(db, q, body, admin_id)


def fix_question(db: Session, q: Question, body: FixIn, admin_id: str, *, mark_checked: bool = False) -> dict:
    """Correct a question, publish it again if it was published, and copy it into the tests that use it
    (re-marking their attempts). mark_checked: the admin checked it while correcting it."""
    was_published = q.status == QuestionStatus.PUBLISHED
    data = _question_in(db, q, body)
    q, warnings = service.update(db, q, data, admin_id)
    db.flush()
    if was_published or q.status == QuestionStatus.IN_REVIEW:
        service.change_status(q, "publish", admin_id, None)
    if mark_checked:
        q.checked_at, q.checked_by_id = clock.now(), uuid.UUID(admin_id)
    db.commit()
    result = reports.apply_to_tests(db, q) if q.status == QuestionStatus.PUBLISHED else {
        "tests_updated": [], "tests_skipped": [], "attempts_remarked": 0}
    closed = reports.resolve_all_open(db, q.id, status=ReportStatus.FIXED, reply=body.reply, admin_id=admin_id) \
        if body.close_reports else 0
    return {**result, "reports_closed": closed, "warnings": [w for w in warnings if "back in review" not in w],
            "question_status": q.status.value}


def remark(db: Session, test: MockTest) -> int:
    db.flush()
    db.expire_all()
    n = 0
    for attempt in db.scalars(select(Attempt).where(Attempt.mock_test_id == test.id,
                                                    Attempt.status.in_(engine.FINISHED))):
        engine.evaluate(db, attempt)
        n += 1
    return n


def remove(db: Session, test: MockTest, mq: MockTestQuestion, mode: str, note: str | None, admin_id: str,
           *, close_reports: bool = True) -> dict:
    if mode not in MODES:
        raise HTTPException(422, detail="Choose drop, bonus or restore.")
    note = (note or "").strip() or None
    question_id = mq.question_id
    if test.status == PublishStatus.DRAFT:
        if mode != "drop":
            raise HTTPException(409, detail="This test is a draft: just drop the question (nobody has taken it).")
        section = mq.section
        section.questions.remove(mq)
        db.commit()
        return {"removed": True, "attempts_remarked": 0, "reports_closed": 0}
    if mode == "drop" and not any(x.id != mq.id for _, _, x in engine.items(test)):
        raise HTTPException(409, detail="That is the last question in the test.")
    mq.removal = MODES[mode]
    mq.removed_at = clock.now() if mode != "restore" else None
    mq.removed_note = note if mode != "restore" else None
    remarked = remark(db, test)
    db.commit()
    closed = 0
    if mode != "restore" and close_reports:
        reply = note or ("This question was removed from the test; no one loses marks for it." if mode == "drop"
                         else "This question now gives full marks to everyone.")
        closed = reports.resolve_all_open(db, question_id, status=ReportStatus.FIXED, reply=reply, admin_id=admin_id)
    return {"removed": False, "attempts_remarked": remarked, "reports_closed": closed}
