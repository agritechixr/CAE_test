"""Students: list tests, take them, see results and their performance over time.

Free tests (demo mocks) are open to every signed-in student. Other tests are listed but
locked until the student has valid access to a test series that includes them.
"""
import uuid
from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore, UserRecord
from app.auth.deps import get_audit_log, get_current_user, get_user_store, opens_every_test
from app.commerce import service as commerce
from app.contact import report_notice, send_notice
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.models import Attempt, AttemptResponse, Examination, MockTest, MockTestQuestion, MockTestSection, Question, Subject, Topic
from app.models.enums import AttemptStatus, PublishStatus
from app.mocktests import analytics, daily, demo as demos, engine, paper_rules
from app.questions import reports
from app.schemas.reports import MyReport, ReportIn
from app.schemas.mocktests import (
    AnswersIn, MarkingNote, Paper, Performance, Result, SaveOut, SwitchSectionIn, TestCard, TestInfo, UnfinishedTest,
    UnlockOption,
)

router = APIRouter(tags=["student: mock tests"])


def _card(test: MockTest, exam: Examination, mine: list[Attempt], cls=TestCard, size: tuple | None = None, **extra):
    """`size`: (questions, marks) when already counted, so that a long list need not load every question."""
    if size is None:
        items = engine.items(test)
        size = len(items), sum((mq.marks for _, _, mq in items), Decimal(0))
    running = next((a for a in mine if a.status == AttemptStatus.IN_PROGRESS), None)
    finished = [a for a in mine if a.status in engine.FINISHED]
    released = engine.answers_released(test)
    best = max((a.score for a in finished if a.score is not None), default=None) if released else None
    last = max(finished, key=lambda a: a.started_at).id if finished else None
    return cls(
        slug=test.slug, title=test.title, exam_code=exam.code, exam_name=exam.short_name, kind=test.kind,
        is_free=test.is_free, duration_minutes=test.duration_minutes, question_count=size[0],
        total_marks=size[1], sections=[s.name for s in test.sections],
        pyq_year=test.pyq_year, paper=test.paper, in_progress_attempt=running.id if running else None, attempts=len(finished),
        best_score=best, last_attempt=last, **extra)


def _lock_info(db: Session, tests: list[MockTest], user: UserRecord) -> dict[int, dict]:
    """Per test: locked? and which series unlock it."""
    paid = [t.id for t in tests if not t.is_free]
    if not paid:
        return {}
    # Admins and testers can open every test (to check it as students see it) without buying a pack.
    unlocked = set(paid) if opens_every_test(user) else commerce.accessible_test_ids(db, user.id)
    today_free = daily.open_id(db)  # today's free GATE AG mock, 10:00 to midnight
    if today_free in paid:
        unlocked.add(today_free)
    offers = commerce.series_offering(db, paid)
    return {tid: {"locked": tid not in unlocked,
                  "unlock_with": [UnlockOption(slug=s.slug, title=s.title, price_paise=s.price_paise, is_free=s.is_free)
                                  for s in offers.get(tid, [])]}
            for tid in paid}


def _open_test(db: Session, slug: str) -> MockTest:
    test = db.scalar(select(MockTest).where(MockTest.slug == slug).options(
        selectinload(MockTest.sections).selectinload(MockTestSection.questions)))
    if test is None or not engine.is_open(test):
        raise HTTPException(404, detail="Test not found.")
    return test


def _my_attempts(db: Session, user: UserRecord, test_ids: list[int]) -> dict[int, list[Attempt]]:
    by_test: dict[int, list[Attempt]] = defaultdict(list)
    if test_ids:
        for a in db.scalars(select(Attempt).where(Attempt.user_id == uuid.UUID(user.id),
                                                  Attempt.mock_test_id.in_(test_ids))):
            by_test[a.mock_test_id].append(a)
    return by_test


@router.get("/tests", response_model=list[TestCard])
def list_tests(
    exam: str | None = Query(None, max_length=40, description="Exam code; default: the student's exams"),
    all_exams: bool = Query(False, alias="all", description="Every exam's tests (the public pages show any exam)"),
    user: UserRecord = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    engine.finalize_expired(db, user_id=user.id)
    codes = [exam.upper()] if exam else [] if all_exams else user.exam_code_list
    # Demos are offered on their full test's card, not listed on their own.
    query = select(MockTest).where(MockTest.status == PublishStatus.PUBLISHED, MockTest.demo_of_id.is_(None)).options(
        selectinload(MockTest.sections))
    if codes:
        query = query.where(MockTest.examination_id.in_(select(Examination.id).where(Examination.code.in_(codes))))
    tests = [t for t in db.scalars(query.order_by(MockTest.published_at.desc(), MockTest.id.desc())) if engine.is_open(t)]
    # Counted in the database: loading the questions of thousands of tests took seconds.
    sizes = {i: (n, marks) for i, n, marks in db.execute(
        select(MockTestQuestion.mock_test_id, func.count(), func.sum(MockTestQuestion.marks))
        .where(MockTestQuestion.removal.is_distinct_from(engine.DROP)).group_by(MockTestQuestion.mock_test_id))}
    exams = {e.id: e for e in db.scalars(select(Examination))}
    mine = _my_attempts(db, user, [t.id for t in tests])
    locks = _lock_info(db, tests, user)
    free_demos = demos.open_demos(db, [t.id for t in tests])
    subject_ids = {t.subject_id for t in tests if t.subject_id}
    topic_ids = {t.topic_id for t in tests if t.topic_id}
    subjects = {x.id: x.name for x in db.scalars(select(Subject).where(Subject.id.in_(subject_ids)))} if subject_ids else {}
    topics = {x.id: x.name for x in db.scalars(select(Topic).where(Topic.id.in_(topic_ids)))} if topic_ids else {}
    return [_card(t, exams[t.examination_id], mine[t.id], size=sizes.get(t.id, (0, Decimal(0))), demo=free_demos.get(t.id), subject=subjects.get(t.subject_id),
                  topic=topics.get(t.topic_id), **locks.get(t.id, {}))
            for t in tests]


@router.get("/tests/{slug}", response_model=TestInfo)
def test_info(slug: str, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    test = _open_test(db, slug)
    exam = db.get(Examination, test.examination_id)
    by_scheme = engine.marking(db, test)
    marking = []
    for s in test.sections:
        rules = by_scheme[s.marking_scheme_id]
        penalties = sorted({engine.penalty(mq, rules) for mq in s.questions})
        marks = sorted({mq.marks for mq in s.questions})
        neg = ("no negative marking" if penalties == [0] else
               "wrong answers cost " + " / ".join(format(p.normalize(), "f") for p in penalties if p) + " marks")
        if rules.get("MCQ", {}).get("skip_choice"):
            neg = ("no mark cut for a wrong answer; 1/3 mark is cut for every question left blank. If you do not want to "
                   "answer a question, choose the last option, \"Not attempted\": it costs nothing")
        marking.append(MarkingNote(section=s.name, text=f"{len(s.questions)} questions of "
                                   f"{' / '.join(format(m.normalize(), 'f') for m in marks)} marks; {neg}."))
    mine = _my_attempts(db, user, [test.id])[test.id]
    extra = _lock_info(db, [test], user).get(test.id, {})
    if test.demo_of_id is not None:
        # A demo: point to the full test and the packs that unlock it.
        full = engine.load_test(db, test.demo_of_id)
        if engine.is_open(full):
            extra["full_test"] = demos.info(full)
            extra["unlock_with"] = _lock_info(db, [full], user).get(full.id, {}).get("unlock_with", [])
    else:
        extra["demo"] = demos.open_demos(db, [test.id]).get(test.id)
    if engine.timed(test):
        extra["section_times"] = [(s.name, s.duration_minutes) for s in test.sections]
    return _card(test, exam, mine, TestInfo, instructions=paper_rules.instructions(test, exam.code), marking=marking,
                 answer_key_release_at=test.answer_key_release_at, **extra)


@router.post("/tests/{slug}/start", response_model=Paper)
def start_test(slug: str, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    test = _open_test(db, slug)
    running = db.scalar(select(Attempt.id).where(Attempt.user_id == uuid.UUID(user.id), Attempt.mock_test_id == test.id,
                                                 Attempt.status == AttemptStatus.IN_PROGRESS))
    # An attempt already running may always be finished, even if access ran out meanwhile.
    if running is None and not opens_every_test(user) and not commerce.can_take(db, test, user.id):
        raise HTTPException(403, detail="This test is part of a paid test series. Get the series to unlock it.")
    attempt = engine.start(db, test, user.id)
    return engine.paper(db, attempt)


@router.get("/attempts/unfinished", response_model=list[UnfinishedTest])
def unfinished_tests(exam: str | None = Query(None, max_length=40, description="Only this exam's tests"),
                     user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    """The student's tests started and not submitted (a test left open is paused first), newest first."""
    engine.finalize_expired(db, user_id=user.id)
    query = select(Attempt, MockTest, Examination).join(MockTest, MockTest.id == Attempt.mock_test_id).join(
        Examination, Examination.id == MockTest.examination_id).where(
        Attempt.user_id == uuid.UUID(user.id), Attempt.status == AttemptStatus.IN_PROGRESS)
    if exam:
        query = query.where(Examination.code == exam.upper())
    rows = db.execute(query.order_by(Attempt.started_at.desc())).all()
    out = []
    for attempt, test, ex in rows:
        engine.pause_if_away(db, attempt)
        if engine.finish_if_expired(db, attempt):
            db.commit()
            continue
        total = db.scalar(select(func.count()).select_from(MockTestQuestion).where(
            MockTestQuestion.mock_test_id == test.id,
            func.coalesce(MockTestQuestion.removal, "") != engine.DROP))
        answered = db.scalar(select(func.count()).select_from(AttemptResponse).where(
            AttemptResponse.attempt_id == attempt.id,
            (AttemptResponse.selected_positions.is_not(None)) | (AttemptResponse.nat_value.is_not(None))))
        out.append(UnfinishedTest(attempt_id=attempt.id, slug=test.slug, title=test.title, exam_code=ex.code,
                                  exam_name=ex.short_name, paused=attempt.paused_at is not None,
                                  seconds_left=engine.seconds_left(attempt), answered=answered or 0, question_count=total or 0,
                                  started_at=attempt.started_at))
    return out


@router.get("/attempts/{attempt_id}", response_model=Paper)
def get_paper(attempt_id: uuid.UUID, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    attempt = engine.get_attempt(db, attempt_id, user.id)
    if engine.finish_if_expired(db, attempt):
        db.commit()
    return engine.paper(db, attempt)


@router.put("/attempts/{attempt_id}/answers", response_model=SaveOut)
def save_answers(attempt_id: uuid.UUID, body: AnswersIn, user: UserRecord = Depends(get_current_user),
                 db: Session = Depends(get_db)):
    attempt = engine.get_attempt(db, attempt_id, user.id, lock=True)
    return engine.save(db, attempt, body.answers)


@router.post("/attempts/{attempt_id}/section", response_model=Paper)
def switch_section(attempt_id: uuid.UUID, body: SwitchSectionIn, user: UserRecord = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    """Separately timed tests: save the open section's answers, pause its clock and open section `to`."""
    attempt = engine.get_attempt(db, attempt_id, user.id, lock=True)
    engine.switch_section(db, attempt, body.to, body.answers)
    return engine.paper(db, attempt)


@router.post("/attempts/{attempt_id}/pause", response_model=Paper)
def pause_attempt(attempt_id: uuid.UUID, body: AnswersIn, user: UserRecord = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """Save the answers sent and stop the clock; the student can resume later (from My tests)."""
    attempt = engine.get_attempt(db, attempt_id, user.id, lock=True)
    engine.pause(db, attempt, body.answers)
    return engine.paper(db, attempt)


@router.post("/attempts/{attempt_id}/resume", response_model=Paper)
def resume_attempt(attempt_id: uuid.UUID, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    """Start the clock again where it stopped."""
    attempt = engine.get_attempt(db, attempt_id, user.id, lock=True)
    engine.resume(db, attempt)
    return engine.paper(db, attempt)


def _names(users: CsvUserStore):
    def name_of(user_id) -> str | None:
        record = users.get(str(user_id))
        return record.name if record else None
    return name_of


@router.post("/attempts/{attempt_id}/submit", response_model=Result)
def submit(attempt_id: uuid.UUID, body: AnswersIn, user: UserRecord = Depends(get_current_user),
           db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log),
           users: CsvUserStore = Depends(get_user_store)):
    attempt = engine.get_attempt(db, attempt_id, user.id, lock=True)
    was_running = attempt.status == AttemptStatus.IN_PROGRESS
    engine.submit(db, attempt, body.answers)
    if was_running:
        audit.record(user.id, f"test.{attempt.status.value}", str(attempt.id),
                     {"test": attempt.mock_test_id, "score": str(attempt.score)})
    return analytics.result(db, attempt, _names(users))


@router.get("/attempts/{attempt_id}/result", response_model=Result)
def get_result(attempt_id: uuid.UUID, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db),
               users: CsvUserStore = Depends(get_user_store)):
    return analytics.result(db, engine.get_attempt(db, attempt_id, user.id), _names(users))


@router.get("/me/performance", response_model=Performance)
def my_performance(user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    return analytics.performance(db, user.id)


# ---------------- reporting a question ----------------

def _mine(r, mq_id: int) -> MyReport:
    return MyReport(question_id=mq_id, reason=r.reason, comment=r.comment, status=r.status,
                    admin_reply=r.admin_reply, created_at=r.created_at)


@router.post("/attempts/{attempt_id}/questions/{question_id}/report", response_model=MyReport)
def report_question(attempt_id: uuid.UUID, question_id: int, body: ReportIn, tasks: BackgroundTasks,
                    user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db),
                    audit: CsvAuditLog = Depends(get_audit_log), settings: Settings = Depends(get_settings)):
    """Report a problem with a question of the student's own attempt (during the test or after)."""
    attempt = engine.get_attempt(db, attempt_id, user.id)
    row, mq = reports.report(db, user_id=user.id, attempt=attempt, mq_id=question_id,
                             reason=body.reason, comment=body.comment)
    audit.record(user.id, "question.report", str(row.id), {"reason": body.reason.value})
    test = db.get(MockTest, attempt.mock_test_id)
    question = db.get(Question, mq.question_id)
    msg = report_notice(settings, student=user.name, test=test.title if test else "-", number=row.question_number,
                        code=question.code if question else None, reason=body.reason.value, comment=row.comment)
    if msg is not None:
        tasks.add_task(send_notice, settings, msg)  # best effort: the report is already saved
    return _mine(row, mq.id)


@router.get("/attempts/{attempt_id}/reports", response_model=list[MyReport])
def my_reports(attempt_id: uuid.UUID, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    attempt = engine.get_attempt(db, attempt_id, user.id)
    return [_mine(r, mq_id) for mq_id, r in reports.mine_for_attempt(db, user.id, attempt).items()]
