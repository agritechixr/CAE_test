"""Student attempts: start, autosave, submit, automatic submission and marking.

Rules:
  * All timing is server-side. deadline_at = started_at + the test's duration.
  * Answers saved up to GRACE_SECONDS after the deadline are accepted (network delay);
    after that the attempt is submitted automatically with what was saved.
  * Each saved answer carries a counter (seq) from the browser; an older save never
    overwrites a newer one, so retries after a lost connection are safe.
  * Submitting twice is harmless: the second call returns the same submitted attempt.
  * Questions are served and marked from the snapshot frozen when the test was published.
  * Separately timed tests (every section has its own minutes, e.g. CWC): each section has its own time bank.
    Only the open section is served and saved, and only its clock runs. The student may switch to any section
    that still has time: the clock of the section left stops and keeps what was not used. When the open
    section's time runs out, the next section with time left opens by itself. The whole test ends when every
    section's time is used, so deadline_at stays started_at + duration. Answers to the section just left are
    still accepted for GRACE_SECONDS (saves still on their way).
  * Pausing: the student may pause a running test and resume it later. While paused nothing can be saved, the
    clocks stand still (they are read at paused_at) and the attempt never expires; resuming moves deadline_at and
    the section clock on by the time paused. An attempt can be paused MAX_PAUSES times (None: no limit).
  * Left early: an open test page saves every few seconds, so last_activity_at shows when the student was last
    there. A running attempt with no activity for AWAY_SECONDS, left while time remained, is paused as from that
    moment instead of being submitted when its time runs out (the student closed the tab, lost the connection...).
    They find it paused, with the time they had left, and resume it. A student who stays until the end is still
    submitted automatically.
"""
import uuid
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from fractions import Fraction

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.evaluation import scoring
from app.mocktests import difficulty, paper_rules
from app.models import Attempt, AttemptResponse, Examination, MarkingScheme, MockTest, MockTestQuestion, MockTestSection
from app.models.enums import AttemptStatus, PublishStatus, QuestionType
from app.schemas.mocktests import AnswerIn, HindiText, Paper, PaperOption, PaperQuestion, SavedResponse, SaveOut

GRACE_SECONDS = 60
AWAY_SECONDS = 60  # no save for this long: the student has left the test page
# Hindi medium: exams whose papers are set in Hindi and English. Other exams (GATE, ICAR ...) are English only, so a
# question shared with them shows its Hindi version only in these exams' tests.
HINDI_MEDIUM = {"BPSC_AE", "RPSC_AE", "UPPSC_AE"}


def hindi_of(exam_code: str, snap: dict, kind=None) -> dict | None:
    """The question's Hindi version for this test, if shown: Hindi-medium exams only, and never in previous-year
    papers (official papers keep their own wording)."""
    if exam_code not in HINDI_MEDIUM or getattr(kind, "value", kind) == "previous_year":
        return None
    return snap.get("hi")
FINISHED = (AttemptStatus.SUBMITTED, AttemptStatus.AUTO_SUBMITTED)


# ---------------- loading ----------------

def load_test(db: Session, test_id: int) -> MockTest:
    return db.scalar(select(MockTest).where(MockTest.id == test_id).options(
        selectinload(MockTest.sections).selectinload(MockTestSection.questions)))


DROP, BONUS = "drop", "bonus"


def items(test: MockTest) -> list[tuple[int, MockTestSection, MockTestQuestion]]:
    """(section index, section, question) in paper order, leaving out questions an admin dropped."""
    return [(i, s, mq) for i, s in enumerate(test.sections) for mq in s.questions if mq.removal != DROP]


def all_items(test: MockTest) -> list[tuple[int, MockTestSection, MockTestQuestion]]:
    """Like items(), dropped questions included (for the admin review)."""
    return [(i, s, mq) for i, s in enumerate(test.sections) for mq in s.questions]


def is_open(test: MockTest) -> bool:
    return test.status == PublishStatus.PUBLISHED and (
        test.release_at is None or clock.aware(test.release_at) <= clock.now())


def answers_released(test: MockTest) -> bool:
    return test.answer_key_release_at is None or clock.aware(test.answer_key_release_at) <= clock.now()


def get_attempt(db: Session, attempt_id: uuid.UUID, user_id: str, *, lock: bool = False) -> Attempt:
    query = select(Attempt).where(Attempt.id == attempt_id)
    if lock:
        query = query.with_for_update()
    attempt = db.scalar(query)
    if attempt is None or str(attempt.user_id) != user_id:
        raise HTTPException(404, detail="Attempt not found.")
    return attempt


def _responses(db: Session, attempt: Attempt) -> dict[int, AttemptResponse]:
    rows = db.scalars(select(AttemptResponse).where(AttemptResponse.attempt_id == attempt.id))
    return {r.mock_test_question_id: r for r in rows}


# ---------------- section timing ----------------

def timed(test: MockTest) -> bool:
    return bool(test.sections) and all(s.duration_minutes for s in test.sections)


class SectionClock:
    """Where a separately timed attempt stands now: the open section, since when, and seconds used per section."""

    def __init__(self, limits: list[int], current: int, since: datetime, used: list[float],
                 prev: int | None, prev_at: datetime | None):
        self.limits, self.current, self.since, self.used = limits, current, since, used
        self.prev, self.prev_at = prev, prev_at

    def left(self, i: int, now: datetime) -> float:
        spent = self.used[i] + ((now - self.since).total_seconds() if i == self.current else 0)
        return max(0.0, self.limits[i] - spent)

    def closes_at(self) -> datetime:
        return self.since + timedelta(seconds=self.limits[self.current] - self.used[self.current])

    def next_with_time(self) -> int | None:
        n = len(self.limits)
        for k in list(range(self.current + 1, n)) + list(range(0, self.current)):
            if self.used[k] < self.limits[k]:
                return k
        return None

    def store(self) -> dict:
        data = {"current": self.current, "since": self.since.isoformat(), "used": [round(u, 3) for u in self.used]}
        if self.prev is not None and self.prev_at is not None:
            data |= {"prev": self.prev, "prev_at": self.prev_at.isoformat()}
        return data


def _now(attempt: Attempt) -> datetime:
    """The attempt's own clock: it stands still while the test is paused."""
    return clock.aware(attempt.paused_at) if attempt.paused_at is not None else clock.now()


def answered_count(db: Session, attempt_id: uuid.UUID) -> int:
    """Questions with an answer saved (a visited question has a response row with no answer in it)."""
    rows = db.execute(select(AttemptResponse.selected_positions, AttemptResponse.nat_value).where(
        AttemptResponse.attempt_id == attempt_id)).all()
    return sum(1 for selected, nat in rows if selected or nat is not None)


def seconds_left(attempt: Attempt) -> int:
    """Whole-test time left on the attempt's own clock (frozen while paused)."""
    return max(0, int((clock.aware(attempt.deadline_at) - _now(attempt)).total_seconds()))


def section_clock(attempt: Attempt, test: MockTest) -> SectionClock:
    """The section clocks now, including the switches the clock made by itself since the last request."""
    limits = [s.duration_minutes * 60 for s in test.sections]
    progress = attempt.section_progress or {}
    if "current" in progress:
        clk = SectionClock(limits, progress["current"], clock.aware(datetime.fromisoformat(progress["since"])),
                           [float(u) for u in progress["used"]], progress.get("prev"),
                           clock.aware(datetime.fromisoformat(progress["prev_at"])) if "prev_at" in progress else None)
    else:  # attempts started before sections could be switched: {"starts": [...]}, earlier sections closed for good
        starts = [clock.aware(datetime.fromisoformat(x)) for x in progress.get("starts", [])]
        starts = starts or [clock.aware(attempt.started_at)]
        cur = len(starts) - 1
        clk = SectionClock(limits, cur, starts[-1], [float(limits[k]) if k < cur else 0.0 for k in range(len(limits))],
                           cur - 1 if cur else None, starts[-1] if cur else None)
    now = _now(attempt)
    while clk.closes_at() <= now:  # the open section ran out: the next one with time opens by itself
        ended = clk.closes_at()
        clk.used[clk.current] = float(limits[clk.current])
        nxt = clk.next_with_time()
        if nxt is None:
            break  # every section used: the test deadline has come
        clk.prev, clk.prev_at, clk.current, clk.since = clk.current, ended, nxt, ended
    return clk


def open_section(attempt: Attempt, test: MockTest) -> tuple[int, datetime, list[int]] | None:
    """(open section, when it closes, whole seconds left per section) for a separately timed test, else None."""
    if not timed(test):
        return None
    clk = section_clock(attempt, test)
    now = _now(attempt)
    return clk.current, clk.closes_at(), [int(clk.left(i, now)) for i in range(len(clk.limits))]


def _writable_sections(attempt: Attempt, test: MockTest) -> set[int] | None:
    if not timed(test):
        return None
    clk = section_clock(attempt, test)
    allowed = {clk.current}
    if clk.prev is not None and clk.prev_at is not None and clock.now() <= clk.prev_at + timedelta(seconds=GRACE_SECONDS):
        allowed.add(clk.prev)  # saves for the section just left, still on their way
    return allowed


# ---------------- starting ----------------

def start(db: Session, test: MockTest, user_id: str) -> Attempt:
    """Resume the student's running attempt, or start a new one."""
    if not is_open(test):
        raise HTTPException(409, detail="This test is not open.")
    uid = uuid.UUID(user_id)
    running = db.scalar(select(Attempt).where(Attempt.user_id == uid, Attempt.mock_test_id == test.id,
                                              Attempt.status == AttemptStatus.IN_PROGRESS))
    if running is not None:
        if finish_if_expired(db, running):
            db.commit()
        else:
            return running
    previous = db.scalar(select(func.count()).select_from(Attempt)
                         .where(Attempt.user_id == uid, Attempt.mock_test_id == test.id)) or 0
    started = clock.now()
    attempt = Attempt(user_id=uid, mock_test_id=test.id, status=AttemptStatus.IN_PROGRESS, started_at=started,
                      deadline_at=started + timedelta(minutes=test.duration_minutes), last_activity_at=started,
                      attempt_number=previous + 1)
    if timed(test):
        attempt.section_progress = {"current": 0, "since": started.isoformat(), "used": [0] * len(test.sections)}
    db.add(attempt)
    try:
        db.commit()
    except IntegrityError:  # two "Start" clicks at once: the database allows one running attempt
        db.rollback()
        attempt = db.scalar(select(Attempt).where(Attempt.user_id == uid, Attempt.mock_test_id == test.id,
                                                  Attempt.status == AttemptStatus.IN_PROGRESS))
        if attempt is None:
            raise
    return attempt


# ---------------- the paper ----------------

def skip_position(mq: MockTestQuestion, rules: dict) -> int | None:
    """Where the "not attempted" choice stands (after the last option), when the paper has one."""
    kind = mq.snapshot["type"]
    return len(mq.snapshot["options"]) if kind == "MCQ" and rules.get(kind, {}).get("skip_choice") else None


def _key(mq: MockTestQuestion, rules: dict) -> scoring.AnswerKey:
    snap = mq.snapshot
    return scoring.AnswerKey(
        type=QuestionType(snap["type"]), marks=mq.marks,
        correct_option_ids=frozenset(i for i, o in enumerate(snap["options"]) if o["is_correct"]),
        nat_min=Decimal(snap["nat_min"]) if snap.get("nat_min") is not None else None,
        nat_max=Decimal(snap["nat_max"]) if snap.get("nat_max") is not None else None,
        negative_override=mq.negative_marks_override, skip_position=skip_position(mq, rules),
    )


def marking(db: Session, test: MockTest) -> dict[int, dict]:
    """marking scheme id -> the rules this test is marked with (the exam's own paper rules applied)."""
    ids = {s.marking_scheme_id for s in test.sections}
    code = db.scalar(select(Examination.code).where(Examination.id == test.examination_id))
    return {m.id: paper_rules.rules(test, code, m.rules)
            for m in db.scalars(select(MarkingScheme).where(MarkingScheme.id.in_(ids)))}


def penalty(mq: MockTestQuestion, rules: dict) -> Decimal:
    key = _key(mq, rules)
    return scoring.to_decimal(scoring.negative_marks(key, rules.get(key.type.value, {})), 2)


def blank_cut(mq: MockTestQuestion, rules: dict) -> Fraction:
    """Marks lost by leaving the question blank."""
    key = _key(mq, rules)
    return scoring.blank_marks(key, rules.get(key.type.value, {}))


def _saved(mq_id: int, r: AttemptResponse) -> SavedResponse:
    return SavedResponse(
        question_id=mq_id, selected=list(r.selected_positions or []),
        nat_value=format(r.nat_value.normalize(), "f") if r.nat_value is not None else None,
        marked_for_review=r.marked_for_review, visited=r.visited, time_spent_seconds=r.time_spent_seconds,
        seq=r.client_seq)


def paper(db: Session, attempt: Attempt) -> Paper:
    test = load_test(db, attempt.mock_test_id)
    exam = db.get(Examination, test.examination_id)
    running = attempt.status == AttemptStatus.IN_PROGRESS
    questions: list[PaperQuestion] = []
    responses: list[SavedResponse] = []
    now_open = open_section(attempt, test) if running else None
    if running:
        by_scheme = marking(db, test)
        saved = _responses(db, attempt)
        for number, (si, section, mq) in enumerate(items(test), start=1):
            if now_open is not None and si != now_open[0]:
                continue  # closed or not yet open
            snap, rules = mq.snapshot, by_scheme[section.marking_scheme_id]
            # Never send is_correct, the NAT answer or the solution while the test is running.
            questions.append(PaperQuestion(
                id=mq.id, number=number, section_index=si, type=QuestionType(snap["type"]), stem=snap["stem"],
                options=[PaperOption(position=i, content=o["content"]) for i, o in enumerate(snap["options"])],
                nat_unit=snap.get("nat_unit"), marks=mq.marks,
                negative_marks=penalty(mq, rules), skip_position=skip_position(mq, rules),
                blank_marks=scoring.to_decimal(blank_cut(mq, rules), 2),
                hi=HindiText(stem=hi["stem"], options=hi["options"]) if (hi := hindi_of(exam.code, snap, test.kind)) else None))
            if mq.id in saved:
                responses.append(_saved(mq.id, saved[mq.id]))
    return Paper(
        attempt_id=attempt.id, test_slug=test.slug, test_title=test.title, exam_name=exam.short_name,
        exam_code=exam.code, hindi_questions=sum(1 for q in questions if q.hi),
        paused=attempt.paused_at is not None,
        paused_at=clock.aware(attempt.paused_at) if attempt.paused_at is not None else None,
        pauses_left=pauses_left(attempt),
        status=attempt.status, server_time=clock.now(), started_at=clock.aware(attempt.started_at),
        deadline_at=clock.aware(attempt.deadline_at), sections=[s.name for s in test.sections],
        questions=questions, responses=responses,
        section_minutes=[s.duration_minutes for s in test.sections] if timed(test) else None,
        current_section=now_open[0] if now_open else None, section_deadline_at=now_open[1] if now_open else None,
        section_left_seconds=now_open[2] if now_open else None)


# ---------------- saving ----------------

def _parse_nat(value: str | None) -> Decimal | None:
    if value is None or not value.strip():
        return None
    try:
        number = Decimal(value.strip())
    except InvalidOperation as exc:
        raise HTTPException(422, detail=f"{value!r} is not a number.") from exc
    if not number.is_finite() or abs(number) >= Decimal("1e12"):
        raise HTTPException(422, detail=f"{value!r} is not a usable number.")
    return number.quantize(Decimal("0.000001"))


def _apply_answers(db: Session, attempt: Attempt, test: MockTest, answers: list[AnswerIn]) -> tuple[int, int]:
    by_id = {mq.id: mq for _, _, mq in all_items(test)}
    section_of = {mq.id: si for si, _, mq in all_items(test)}
    by_scheme = marking(db, test)
    rules_of = {mq.id: by_scheme[s.marking_scheme_id] for _, s, mq in all_items(test)}
    writable = _writable_sections(attempt, test)
    saved = _responses(db, attempt)
    elapsed = int((clock.now() - clock.aware(attempt.started_at)).total_seconds()) + GRACE_SECONDS
    stored = ignored = 0
    for a in answers:
        mq = by_id.get(a.question_id)
        if mq is None:
            raise HTTPException(422, detail="That question is not in this test.")
        if mq.removal == DROP:
            ignored += 1  # dropped while the student had the paper open
            continue
        if writable is not None and section_of[mq.id] not in writable:
            ignored += 1  # that section is closed (or not open yet)
            continue
        snap = mq.snapshot
        qtype = QuestionType(snap["type"])
        selected = sorted(set(a.selected))
        if any((p < 0 or p >= len(snap["options"])) and p != skip_position(mq, rules_of[mq.id]) for p in selected):
            raise HTTPException(422, detail="Unknown option.")
        if qtype == QuestionType.MCQ and len(selected) > 1:
            raise HTTPException(422, detail="Choose only one option.")
        if qtype == QuestionType.NAT and selected:
            raise HTTPException(422, detail="Type the answer for a numerical question.")
        nat = _parse_nat(a.nat_value) if qtype == QuestionType.NAT else None

        row = saved.get(mq.id)
        if row is not None and a.seq <= row.client_seq:
            ignored += 1  # an older save arriving late
            continue
        if row is None:
            row = AttemptResponse(attempt_id=attempt.id, mock_test_question_id=mq.id, client_seq=0)
            db.add(row)
            saved[mq.id] = row
        row.selected_positions = selected
        row.nat_value = nat
        row.marked_for_review = a.marked_for_review
        row.visited = a.visited or bool(selected) or nat is not None
        row.time_spent_seconds = min(a.time_spent_seconds, elapsed)  # cannot exceed the time since starting
        row.client_seq = a.seq
        stored += 1
    return stored, ignored


def expired(attempt: Attempt) -> bool:
    if attempt.paused_at is not None:
        return False  # the clock stands still while paused
    return clock.now() > clock.aware(attempt.deadline_at) + timedelta(seconds=GRACE_SECONDS)


def pause_if_away(db: Session, attempt: Attempt, *, commit: bool = True) -> bool:
    """Pause a running attempt the student left with time to spare, as from their last activity. True if paused."""
    if attempt.status != AttemptStatus.IN_PROGRESS or attempt.paused_at is not None or attempt.last_activity_at is None:
        return False
    last = clock.aware(attempt.last_activity_at)
    away = timedelta(seconds=AWAY_SECONDS)
    if clock.now() - last <= away or last + away >= clock.aware(attempt.deadline_at):
        return False  # still there, or was there until (nearly) the end
    test = load_test(db, attempt.mock_test_id)
    attempt.paused_at = last
    if timed(test):
        attempt.section_progress = section_clock(attempt, test).store()  # read at paused_at
    attempt.pause_count = (attempt.pause_count or 0) + 1
    if commit:
        db.commit()
    return True


def _not_paused(attempt: Attempt) -> None:
    if attempt.paused_at is not None:
        raise HTTPException(423, detail="The test is paused: resume it to continue.")


# Pauses allowed per attempt; None = no limit, so a long test can be done in several sittings. A number brings the
# limit back (the site then shows the pauses left). It counts the pauses already used, so running tests are affected.
MAX_PAUSES: int | None = None


def pauses_left(attempt: Attempt) -> int | None:
    """None when pauses are not limited."""
    if MAX_PAUSES is None:
        return None
    return max(0, MAX_PAUSES - (attempt.pause_count or 0))


def pause(db: Session, attempt: Attempt, answers: list[AnswerIn]) -> Attempt:
    """Save the answers sent and stop the clock. Pausing an already paused test is harmless."""
    if attempt.status != AttemptStatus.IN_PROGRESS:
        raise HTTPException(409, detail="This test has already been submitted.")
    if attempt.paused_at is not None or pause_if_away(db, attempt):
        return attempt
    if expired(attempt):
        finish(db, attempt, auto=True)
        db.commit()
        raise HTTPException(409, detail="Time is up: your test was submitted with the answers saved so far.")
    if pauses_left(attempt) == 0:
        raise HTTPException(409, detail=f"You have used all {MAX_PAUSES} pauses for this test.")
    test = load_test(db, attempt.mock_test_id)
    if answers:
        _apply_answers(db, attempt, test, answers)
    now = clock.now()
    if timed(test):
        attempt.section_progress = section_clock(attempt, test).store()  # keep any switch the clock made itself
    attempt.paused_at = now
    attempt.pause_count = (attempt.pause_count or 0) + 1
    attempt.last_activity_at = now
    db.commit()
    return attempt


def resume(db: Session, attempt: Attempt) -> Attempt:
    """Start the clock again: every deadline moves on by the time paused."""
    if attempt.status != AttemptStatus.IN_PROGRESS:
        raise HTTPException(409, detail="This test has already been submitted.")
    if attempt.paused_at is None:
        return attempt
    test = load_test(db, attempt.mock_test_id)
    now = clock.now()
    shift = now - clock.aware(attempt.paused_at)
    if timed(test):
        clk = section_clock(attempt, test)  # read at paused_at
        clk.since += shift
        if clk.prev_at is not None:
            clk.prev_at += shift
        attempt.section_progress = clk.store()
    attempt.deadline_at = clock.aware(attempt.deadline_at) + shift
    attempt.paused_seconds = (attempt.paused_seconds or 0) + int(shift.total_seconds())
    attempt.paused_at = None
    attempt.last_activity_at = now
    db.commit()
    return attempt


def save(db: Session, attempt: Attempt, answers: list[AnswerIn]) -> SaveOut:
    if attempt.status != AttemptStatus.IN_PROGRESS:
        raise HTTPException(409, detail="This test has already been submitted.")
    pause_if_away(db, attempt)
    if expired(attempt):
        finish(db, attempt, auto=True)
        db.commit()
        raise HTTPException(409, detail="Time is up: your test was submitted with the answers saved so far.")
    _not_paused(attempt)
    test = load_test(db, attempt.mock_test_id)
    stored, ignored = _apply_answers(db, attempt, test, answers)
    attempt.last_activity_at = clock.now()
    db.commit()
    now_open = open_section(attempt, test)
    return SaveOut(saved=stored, ignored=ignored, status=attempt.status, server_time=clock.now(),
                   deadline_at=clock.aware(attempt.deadline_at), current_section=now_open[0] if now_open else None,
                   section_deadline_at=now_open[1] if now_open else None,
                   section_left_seconds=now_open[2] if now_open else None)


def switch_section(db: Session, attempt: Attempt, to: int, answers: list[AnswerIn]) -> Attempt:
    """Save the open section's answers, stop its clock and open section `to` (which must still have time)."""
    if attempt.status != AttemptStatus.IN_PROGRESS:
        raise HTTPException(409, detail="This test has already been submitted.")
    pause_if_away(db, attempt)
    if expired(attempt):
        finish(db, attempt, auto=True)
        db.commit()
        raise HTTPException(409, detail="Time is up: your test was submitted with the answers saved so far.")
    _not_paused(attempt)
    test = load_test(db, attempt.mock_test_id)
    if not timed(test):
        raise HTTPException(409, detail="This test has no separately timed sections.")
    if not 0 <= to < len(test.sections):
        raise HTTPException(422, detail="There is no such section.")
    if answers:
        _apply_answers(db, attempt, test, answers)
    clk = section_clock(attempt, test)
    now = clock.now()
    if to != clk.current:
        if clk.left(to, now) <= 0:
            raise HTTPException(409, detail=f"The time for {test.sections[to].name} is used up.")
        clk.used[clk.current] = min(float(clk.limits[clk.current]),
                                    clk.used[clk.current] + (now - clk.since).total_seconds())
        clk.prev, clk.prev_at, clk.current, clk.since = clk.current, now, to, now
    attempt.section_progress = clk.store()
    attempt.last_activity_at = now
    db.commit()
    return attempt


def submit(db: Session, attempt: Attempt, answers: list[AnswerIn]) -> Attempt:
    if attempt.status in FINISHED:
        return attempt  # already submitted (double click, retry after a lost response)
    if expired(attempt) and pause_if_away(db, attempt):
        raise HTTPException(423, detail="You were away, so the test was paused: resume it to continue.")
    test = load_test(db, attempt.mock_test_id)
    late = expired(attempt)
    if answers and not late and attempt.paused_at is None:
        _apply_answers(db, attempt, test, answers)
    if attempt.paused_at is not None:  # submitted from the paused screen: the pause ends here
        attempt.paused_seconds = (attempt.paused_seconds or 0) + int(
            (clock.now() - clock.aware(attempt.paused_at)).total_seconds())
        attempt.paused_at = None
    finish(db, attempt, auto=late)
    db.commit()
    return attempt


# ---------------- marking ----------------

def finish(db: Session, attempt: Attempt, *, auto: bool) -> None:
    """Close the attempt and mark it."""
    db.flush()
    attempt.status = AttemptStatus.AUTO_SUBMITTED if auto else AttemptStatus.SUBMITTED
    now = clock.now()
    deadline = clock.aware(attempt.deadline_at)
    attempt.submitted_at = min(now, deadline) if auto else now
    evaluate(db, attempt)
    if attempt.attempt_number == 1:  # only first attempts measure how hard the questions are
        db.flush()
        difficulty.refresh_for_test(db, attempt.mock_test_id)


def evaluate(db: Session, attempt: Attempt) -> None:
    test = load_test(db, attempt.mock_test_id)
    by_scheme = marking(db, test)
    saved = _responses(db, attempt)
    total = maximum = Fraction(0)
    correct = incorrect = unanswered = 0
    sections = []
    for section in test.sections:
        rules = by_scheme[section.marking_scheme_id]
        s_score = s_max = Fraction(0)
        s_counts = {"correct": 0, "incorrect": 0, "partial": 0, "unanswered": 0}
        for mq in section.questions:
            if mq.removal == DROP:
                continue
            key = _key(mq, rules)
            r = saved.get(mq.id)
            answer = scoring.StudentAnswer(selected_option_ids=frozenset(r.selected_positions or []),
                                           nat_value=r.nat_value) if r else None
            outcome = scoring.score_question(key, answer, rules)
            if mq.removal == BONUS:  # everyone gets the full marks, answered or not
                outcome = scoring.Outcome(attempted=True, is_correct=True, marks=Fraction(str(mq.marks)))
            if r is not None:
                r.is_correct = outcome.is_correct
                r.marks_awarded = scoring.to_decimal(outcome.marks)
            s_score += outcome.marks
            s_max += Fraction(str(mq.marks))
            if not outcome.attempted:
                s_counts["unanswered"] += 1
            elif outcome.is_correct:
                s_counts["correct"] += 1
            elif outcome.marks > 0:
                s_counts["partial"] += 1
            else:
                s_counts["incorrect"] += 1
        sections.append({"name": section.name, "score": str(scoring.to_decimal(s_score)),
                         "max_score": str(scoring.to_decimal(s_max)), **s_counts})
        total += s_score
        maximum += s_max
        correct += s_counts["correct"]
        incorrect += s_counts["incorrect"] + s_counts["partial"]
        unanswered += s_counts["unanswered"]
    attempt.score = scoring.to_decimal(total)
    attempt.max_score = scoring.to_decimal(maximum)
    attempt.correct_count = correct
    attempt.incorrect_count = incorrect
    attempt.unanswered_count = unanswered
    attempt.section_scores = {"sections": sections}
    attempt.evaluated_at = clock.now()


def finish_if_expired(db: Session, attempt: Attempt) -> bool:
    if attempt.status == AttemptStatus.IN_PROGRESS and not pause_if_away(db, attempt) and expired(attempt):
        finish(db, attempt, auto=True)
        return True
    return False


def finalize_expired(db: Session, *, mock_test_id: int | None = None, user_id: str | None = None) -> int:
    """Submit every running attempt whose time ran out; one the student left with time to spare is paused."""
    cutoff = clock.now() - timedelta(seconds=GRACE_SECONDS)
    query = select(Attempt).where(Attempt.status == AttemptStatus.IN_PROGRESS, Attempt.deadline_at < cutoff,
                                  Attempt.paused_at.is_(None))
    if mock_test_id is not None:
        query = query.where(Attempt.mock_test_id == mock_test_id)
    if user_id is not None:
        query = query.where(Attempt.user_id == uuid.UUID(user_id))
    count = paused = 0
    for attempt in db.scalars(query.with_for_update(skip_locked=True)).all():
        if pause_if_away(db, attempt, commit=False):
            paused += 1
            continue
        finish(db, attempt, auto=True)
        count += 1
    if count or paused:
        db.commit()
    return count
