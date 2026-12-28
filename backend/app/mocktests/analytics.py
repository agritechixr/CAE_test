"""Results and performance analytics.

Ranking: each student's FIRST finished attempt at a test is ranked; later attempts are
practice and are shown "as if" ranked, but never change other students' ranks.
Percentile = share of the other ranked students scoring lower (ties count half).
Nothing that reveals answers is returned before the test's answer_key_release_at.
"""
import uuid
from datetime import datetime
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.evaluation import scoring
from app.models import (
    Attempt, AttemptResponse, Examination, ExaminationSubject, MockTest, MockTestQuestion, Question, Subject, Topic,
)
from app.models.enums import AttemptStatus, MockTestKind, PublishStatus, QuestionType
from app.mocktests import difficulty, engine
from app.mocktests.syllabus import Syllabus
from app.questions import option_notes
from app.schemas.mocktests import (
    AttemptHistoryItem, Breakdown, Comparison, HindiText, HistoryPoint, LeaderRow, PaperOption, Performance, PracticeTest,
    PracticeTopic, QuestionReview, Result, SubjectTrend,
)

STRONG_AT = 70.0  # % of the marks in a subject
WEAK_BELOW = 40.0
MIN_QUESTIONS_FOR_LEVEL = 2
LEADERBOARD_SIZE = 10
PRACTICE_BELOW = 50.0  # % of a topic's marks: below this the topic is offered for practice
PRACTICE_TOPICS = 3
PRACTICE_TESTS = 3  # chapter tests suggested per topic


@dataclass
class Row:
    number: int
    section: str
    subject: str
    topic: str | None
    snap: dict
    marks: Decimal
    response: AttemptResponse | None
    outcome: str
    awarded: Decimal
    time: int
    bonus: bool = False
    skip_position: int | None = None  # the paper's "not attempted" choice


def _pct(part, whole) -> float | None:
    return round(float(part) * 100 / float(whole), 1) if whole else None


def _outcome(r: AttemptResponse | None) -> str:
    if r is None or (not r.selected_positions and r.nat_value is None) or r.is_correct is None:
        return "unanswered"  # nothing marked, or the "not attempted" choice
    if r.is_correct:
        return "correct"
    return "partial" if (r.marks_awarded or 0) > 0 else "incorrect"


class ExamLabels:
    """Subject and topic names for results, in the words of the test's own exam.

    A test can hold questions from another exam's bank (matched through the syllabus crosswalk). Their
    snapshot names the other exam's subject (e.g. "Agricultural Engineering Paper 1 (BPSC)" in a GATE
    test); they are shown under the test exam's subject and topic that cover them instead. A question
    with no match keeps its own names."""

    def __init__(self, db: Session):
        self.db = db
        self._syllabus: Syllabus | None = None
        self._targets: dict[int, tuple[set[int], object]] = {}
        self._subjects: dict[int, str] | None = None
        self._topics: dict[int, tuple[str, int]] | None = None
        self._cache: dict[tuple[int, int | None, int | None], tuple[str | None, str | None] | None] = {}

    def _for_exam(self, exam_id: int):
        if exam_id not in self._targets:
            ids = set(self.db.scalars(select(ExaminationSubject.subject_id)
                                      .where(ExaminationSubject.examination_id == exam_id)))
            if self._syllabus is None:
                self._syllabus = Syllabus(self.db)
                self._subjects = dict(self.db.execute(select(Subject.id, Subject.name)).all())
                self._topics = {t: (n, s) for t, n, s in self.db.execute(select(Topic.id, Topic.name, Topic.subject_id))}
            self._targets[exam_id] = (ids, self._syllabus.subject_target(sorted(ids)))
        return self._targets[exam_id]

    def names(self, exam_id: int, snap: dict) -> tuple[str, str | None]:
        own = (snap.get("subject_name") or "—", snap.get("topic_name"))
        subject_id, topic_id = snap.get("subject_id"), snap.get("topic_id")
        if subject_id is None:
            return own
        key = (exam_id, subject_id, topic_id)
        if key not in self._cache:
            ids, target = self._for_exam(exam_id)
            found = None
            if subject_id not in ids:
                group = target.group(topic_id, subject_id)
                if group is not None and group > 0 and group in self._topics:
                    topic_name, topic_subject = self._topics[group]
                    found = (self._subjects.get(topic_subject), topic_name)
            self._cache[key] = found
        found = self._cache[key]
        return (found[0] or own[0], found[1] or own[1]) if found else own


def rows(db: Session, attempt: Attempt, test: MockTest, labels: ExamLabels | None = None) -> list[Row]:
    labels = labels or ExamLabels(db)
    saved = {r.mock_test_question_id: r for r in
             db.scalars(select(AttemptResponse).where(AttemptResponse.attempt_id == attempt.id))}
    out = []
    marking = engine.marking(db, test)
    for number, (_, section, mq) in enumerate(engine.items(test), start=1):
        r = saved.get(mq.id)
        rules = marking[section.marking_scheme_id]
        bonus = mq.removal == engine.BONUS  # full marks to everyone
        subject, topic = labels.names(test.examination_id, mq.snapshot)
        out.append(Row(number=number, section=section.name, subject=subject,
                       topic=topic, snap=mq.snapshot, marks=mq.marks, response=r,
                       outcome="correct" if bonus else _outcome(r),
                       awarded=mq.marks if bonus else (r.marks_awarded if r and r.marks_awarded is not None
                                               else scoring.to_decimal(-engine.blank_cut(mq, rules))),
                       time=r.time_spent_seconds if r else 0, bonus=bonus,
                       skip_position=engine.skip_position(mq, rules)))
    return out


def _level(score: Decimal, maximum: Decimal, questions: int) -> str:
    if questions < MIN_QUESTIONS_FOR_LEVEL or not maximum:
        return "too_few"
    pct = float(score) * 100 / float(maximum)
    return "strong" if pct >= STRONG_AT else "weak" if pct < WEAK_BELOW else "average"


def breakdown(items: list[Row], key, *, with_level: bool = False) -> list[Breakdown]:
    groups: dict[str, list[Row]] = defaultdict(list)
    order: list[str] = []
    for row in items:
        name = key(row)
        if name is None:
            continue
        if name not in groups:
            order.append(name)
        groups[name].append(row)
    result = []
    for name in order:
        g = groups[name]
        counts = {k: sum(1 for r in g if r.outcome == k) for k in ("correct", "incorrect", "partial", "unanswered")}
        attempted = len(g) - counts["unanswered"]
        score = sum((r.awarded for r in g), Decimal(0))
        maximum = sum((r.marks for r in g), Decimal(0))
        result.append(Breakdown(
            name=name, questions=len(g), **counts, score=score.normalize() if score else Decimal(0),
            max_score=maximum, accuracy=_pct(counts["correct"], attempted), time_seconds=sum(r.time for r in g),
            level=_level(score, maximum, len(g)) if with_level else None))
    return result


@dataclass(frozen=True)
class Ranked:
    """The few columns ranking needs (not whole ORM objects: there can be thousands)."""
    id: uuid.UUID
    score: Decimal | None
    started_at: datetime
    submitted_at: datetime | None
    paused_seconds: int = 0
    user_id: uuid.UUID | None = None


def _ranked_filter(test_id: int):
    return (Attempt.mock_test_id == test_id, Attempt.attempt_number == 1, Attempt.status.in_(engine.FINISHED))


def ranked_attempts(db: Session, test_id: int) -> list[Ranked]:
    rows = db.execute(select(Attempt.id, Attempt.score, Attempt.started_at, Attempt.submitted_at,
                             Attempt.paused_seconds, Attempt.user_id).where(*_ranked_filter(test_id))).all()
    return [Ranked(*r) for r in rows]


def _duration(a: Attempt) -> int | None:
    if a.submitted_at is None:
        return None
    spent = (clock.aware(a.submitted_at) - clock.aware(a.started_at)).total_seconds() - (a.paused_seconds or 0)
    return max(0, int(spent))  # time paused is not time taken


def rank_of(attempt: Attempt, ranked: list[Attempt]) -> tuple[int | None, float | None, int, bool]:
    """(rank, percentile, candidates, counted in ranking)."""
    counted = any(a.id == attempt.id for a in ranked)
    others = [a.score for a in ranked if a.id != attempt.id and a.score is not None]
    mine = attempt.score
    if mine is None:
        return None, None, len(ranked), counted
    rank = 1 + sum(1 for s in others if s > mine)
    percentile = None
    if others:
        below = sum(1 for s in others if s < mine) + 0.5 * sum(1 for s in others if s == mine)
        percentile = round(100 * below / len(others), 1)
    return rank, percentile, len(ranked), counted


def comparison(db: Session, attempt: Attempt, test: MockTest, ranked: list[Ranked] | None = None) -> Comparison:
    ranked = ranked_attempts(db, test.id) if ranked is None else ranked
    rank, percentile, candidates, counted = rank_of(attempt, ranked)
    scores = [a.score for a in ranked if a.score is not None]
    times = [d for d in (_duration(a) for a in ranked) if d is not None]
    maximum = attempt.max_score or Decimal(0)
    buckets = [{"from": i * 10, "to": (i + 1) * 10, "count": 0, "mine": False} for i in range(10)]

    def bucket(score: Decimal) -> int:
        pct = float(score) * 100 / float(maximum) if maximum else 0
        return min(9, max(0, int(pct // 10)))

    for s in scores:
        buckets[bucket(s)]["count"] += 1
    if attempt.score is not None:
        buckets[bucket(attempt.score)]["mine"] = True
    return Comparison(
        candidates=candidates, rank=rank, percentile=percentile, counted_in_ranking=counted,
        topper_score=max(scores) if scores else None,
        average_score=(sum(scores, Decimal(0)) / len(scores)).quantize(Decimal("0.01")) if scores else None,
        average_time_seconds=round(sum(times) / len(times)) if times else None, score_distribution=buckets)


def topper(ranked: list[Ranked]) -> Ranked | None:
    """The best first attempt: highest score, then less time."""
    scored = [a for a in ranked if a.score is not None]
    if not scored:
        return None
    return min(scored, key=lambda a: (-a.score, _duration(a) if _duration(a) is not None else 10 ** 9))


def short_name(name: str | None) -> str:
    """'Ravi Kumar' -> 'Ravi K.': enough to recognise yourself, not enough to identify others."""
    parts = (name or "").split()
    if not parts:
        return "Student"
    return parts[0][:20] + (f" {parts[-1][0]}." if len(parts) > 1 else "")


def leaderboard(attempt: Attempt, ranked: list[Ranked], name_of) -> list[LeaderRow]:
    """The top first attempts by score (ties: less time first). The student's own row is added if not in the top."""
    scored = sorted((a for a in ranked if a.score is not None),
                    key=lambda a: (-a.score, _duration(a) if _duration(a) is not None else 10 ** 9))
    out, rank, prev = [], 0, None
    for i, a in enumerate(scored, start=1):
        if a.score != prev:
            rank, prev = i, a.score
        mine = a.id == attempt.id
        if i <= LEADERBOARD_SIZE or mine:
            out.append(LeaderRow(rank=rank, name=short_name(name_of(a.user_id) if a.user_id else None),
                                 score=a.score.normalize(), time_seconds=_duration(a), me=mine))
    return out


def practice(db: Session, attempt: Attempt, test: MockTest, items: list[Row]) -> list[PracticeTopic]:
    """The attempt's weakest topics, each with the exam's chapter tests that ask most about it."""
    groups: dict[int, list[Row]] = defaultdict(list)
    for r in items:
        if r.snap.get("topic_id"):
            groups[r.snap["topic_id"]].append(r)
    weak = []
    for topic_id, g in groups.items():
        missed = sum(1 for r in g if r.outcome != "correct")
        maximum = sum((r.marks for r in g), Decimal(0))
        if not missed or not maximum:
            continue
        pct = float(sum((r.awarded for r in g), Decimal(0))) * 100 / float(maximum)
        if pct < PRACTICE_BELOW:
            weak.append((pct, -missed, topic_id, g))
    weak.sort(key=lambda w: (w[0], w[1]))
    if not weak:
        return []
    done = set(db.scalars(select(Attempt.mock_test_id).where(
        Attempt.user_id == attempt.user_id, Attempt.status.in_(engine.FINISHED))))
    out = []
    for pct, minus_missed, topic_id, g in weak[:PRACTICE_TOPICS]:
        topic_ids = {topic_id, *db.scalars(select(Topic.id).where(Topic.parent_id == topic_id))}
        n = func.count(MockTestQuestion.id)
        found = db.execute(
            select(MockTest.id, MockTest.slug, MockTest.title, n)
            .join(MockTestQuestion, MockTestQuestion.mock_test_id == MockTest.id)
            .join(Question, Question.id == MockTestQuestion.question_id)
            .where(Question.topic_id.in_(topic_ids), MockTest.examination_id == test.examination_id,
                   MockTest.status == PublishStatus.PUBLISHED, MockTest.demo_of_id.is_(None), MockTest.id != test.id,
                   MockTest.kind.in_([MockTestKind.TOPIC_WISE, MockTestKind.SUBJECT_WISE]))
            .group_by(MockTest.id).order_by(n.desc(), MockTest.title).limit(PRACTICE_TESTS)).all()
        out.append(PracticeTopic(
            topic=g[0].topic or g[0].snap.get("topic_name") or "", subject=g[0].subject, score_percent=round(pct, 1),
            missed=-minus_missed,
            tests=[PracticeTest(slug=slug, title=title, questions_on_topic=count, done=tid in done)
                   for tid, slug, title, count in found]))
    return out


def _question_stats(db: Session, test_id: int, n: int) -> dict[int, tuple[int, float]]:
    """Per question: (average seconds spent, % of ranked students correct), added up by the database."""
    if not n:
        return {}
    rows_ = db.execute(
        select(AttemptResponse.mock_test_question_id, func.sum(AttemptResponse.time_spent_seconds),
               func.sum(case((AttemptResponse.is_correct.is_(True), 1), else_=0)))
        .where(AttemptResponse.attempt_id.in_(select(Attempt.id).where(*_ranked_filter(test_id))))
        .group_by(AttemptResponse.mock_test_question_id)).all()
    return {qid: (round((spent or 0) / n), round((right or 0) * 100 / n, 1)) for qid, spent, right in rows_}


def _fmt(value: Decimal | None) -> str | None:
    return format(value.normalize(), "f") if value is not None else None


def result(db: Session, attempt: Attempt, name_of=lambda user_id: None) -> Result:
    """name_of(user_id) gives a student's name, for the leaderboard."""
    if engine.finish_if_expired(db, attempt):
        db.commit()
    if attempt.status == AttemptStatus.IN_PROGRESS:
        raise HTTPException(409, detail="This test is still running. Submit it to see the result.")
    test = engine.load_test(db, attempt.mock_test_id)
    exam = db.get(Examination, test.examination_id)
    released = engine.answers_released(test)
    base = Result(
        attempt_id=attempt.id, test_slug=test.slug, test_title=test.title, exam_name=exam.short_name,
        full_test_slug=db.scalar(select(MockTest.slug).where(MockTest.id == test.demo_of_id)) if test.demo_of_id else None,
        status=attempt.status, attempt_number=attempt.attempt_number, started_at=clock.aware(attempt.started_at),
        submitted_at=clock.aware(attempt.submitted_at), released=released,
        answer_key_release_at=clock.aware(test.answer_key_release_at))
    if not released:
        return base  # scores reveal answers: wait for the release time

    engine.finalize_expired(db, mock_test_id=test.id)
    items = rows(db, attempt, test)
    subjects = breakdown(items, lambda r: r.subject, with_level=True)
    attempted = sum(1 for r in items if r.outcome != "unanswered")
    correct = sum(1 for r in items if r.outcome == "correct")
    ranked = ranked_attempts(db, test.id)
    stats = _question_stats(db, test.id, len(ranked))
    mq_ids = [mq.id for _, _, mq in engine.items(test)]
    mine = list(db.scalars(select(Attempt).where(
        Attempt.user_id == attempt.user_id, Attempt.mock_test_id == test.id, Attempt.status.in_(engine.FINISHED))
        .order_by(Attempt.started_at)))

    base.score, base.max_score = attempt.score, attempt.max_score
    base.percentage = _pct(attempt.score, attempt.max_score)
    base.correct = correct
    base.incorrect = sum(1 for r in items if r.outcome == "incorrect")
    base.partial = sum(1 for r in items if r.outcome == "partial")
    base.unanswered = len(items) - attempted
    base.accuracy = _pct(correct, attempted)
    base.time_taken_seconds = _duration(attempt)
    base.sections = breakdown(items, lambda r: r.section)
    base.subjects = subjects
    base.topics = breakdown(items, lambda r: r.topic)
    base.strong_subjects = [s.name for s in subjects if s.level == "strong"]
    base.weak_subjects = [s.name for s in subjects if s.level == "weak"]
    base.comparison = comparison(db, attempt, test, ranked)
    base.leaderboard = leaderboard(attempt, ranked, name_of)
    base.practice = practice(db, attempt, test, items)
    base.previous_attempts = [HistoryPoint(attempt_id=a.id, submitted_at=clock.aware(a.submitted_at),
                                           score=a.score or 0, max_score=a.max_score or 0,
                                           percentage=_pct(a.score or 0, a.max_score) or 0.0) for a in mine]
    mqs = [mq for _, _, mq in engine.items(test)]
    levels = difficulty.effective_levels(db, {mq.question_id for mq in mqs})
    level_by_number = {row.number: levels.get(mq.question_id, ("medium", "author")) for row, mq in zip(items, mqs)}
    base.difficulty = sorted(breakdown(items, lambda r: level_by_number[r.number][0]),
                             key=lambda b: difficulty.LEVELS.index(b.name))
    top = topper(ranked)
    base.topper_is_me = top is not None and top.id == attempt.id
    top_responses = {r.mock_test_question_id: r for r in db.scalars(
        select(AttemptResponse).where(AttemptResponse.attempt_id == top.id))} if top else {}
    notes = option_notes.for_snapshots(db, {mq.question_id: row.snap for row, mq in zip(items, mqs)})
    notes_by_number = {row.number: notes.get(mq.question_id) for row, mq in zip(items, mqs)}
    reviews = []
    for row, mq_id in zip(items, mq_ids):
        snap, r = row.snap, row.response
        avg_time, rate = stats.get(mq_id, (None, None)) if ranked else (None, None)
        tr = top_responses.get(mq_id)
        level, level_source = level_by_number[row.number]
        reviews.append(QuestionReview(
            id=mq_id, number=row.number, section=row.section, subject=row.subject, topic=row.topic,
            type=QuestionType(snap["type"]), stem=snap["stem"],
            options=[PaperOption(position=i, content=o["content"]) for i, o in enumerate(snap["options"])],
            correct_positions=[i for i, o in enumerate(snap["options"]) if o["is_correct"]],
            nat_answer_min=snap.get("nat_min"), nat_answer_max=snap.get("nat_max"), nat_unit=snap.get("nat_unit"),
            selected=list(r.selected_positions or []) if r else [], nat_value=_fmt(r.nat_value) if r else None,
            outcome=row.outcome, marks=row.marks, marks_awarded=row.awarded, time_spent_seconds=row.time,
            marked_for_review=bool(r and r.marked_for_review), solution=snap.get("solution"),
            average_time_seconds=avg_time if avg_time is not None else (0 if ranked else None),
            correct_rate=rate if rate is not None else (0.0 if ranked else None), bonus=row.bonus,
            skip_position=row.skip_position,
            difficulty=level, difficulty_source=level_source,
            topper_outcome=(("correct" if row.bonus else _outcome(tr)) if top else None),
            topper_time_seconds=(tr.time_spent_seconds if tr else 0) if top else None,
            topper_selected=list(tr.selected_positions or []) if tr else ([] if top else None),
            topper_nat_value=_fmt(tr.nat_value) if tr else None,
            hi=HindiText(**hi) if (hi := engine.hindi_of(exam.code, snap, test.kind)) else None,
            option_notes=notes_by_number[row.number]))
    base.questions = reviews
    return base


def performance(db: Session, user_id: str) -> Performance:
    engine.finalize_expired(db, user_id=user_id)
    attempts = list(db.scalars(select(Attempt).where(Attempt.user_id == uuid.UUID(user_id))
                               .order_by(Attempt.started_at.desc())))
    tests: dict[int, MockTest] = {}
    exams: dict[int, Examination] = {}
    ranked_cache: dict[int, list[Attempt]] = {}
    history: list[AttemptHistoryItem] = []
    subject_rows: list[Row] = []
    labels = ExamLabels(db)
    for a in attempts:
        test = tests.get(a.mock_test_id) or engine.load_test(db, a.mock_test_id)
        tests[test.id] = test
        exam = exams.get(test.examination_id) or db.get(Examination, test.examination_id)
        exams[exam.id] = exam
        finished = a.status in engine.FINISHED
        released = finished and engine.answers_released(test)
        rank = percentile = candidates = None
        if released:
            ranked = ranked_cache.setdefault(test.id, ranked_attempts(db, test.id))
            rank, percentile, candidates, _ = rank_of(a, ranked)
            subject_rows.extend(rows(db, a, test, labels))
        history.append(AttemptHistoryItem(
            attempt_id=a.id, test_slug=test.slug, test_title=test.title, exam_code=exam.code, kind=test.kind,
            status=a.status, attempt_number=a.attempt_number, started_at=clock.aware(a.started_at),
            submitted_at=clock.aware(a.submitted_at), released=released,
            score=a.score if released else None, max_score=a.max_score if released else None,
            percentage=_pct(a.score, a.max_score) if released else None,
            rank=rank, candidates=candidates, percentile=percentile))

    trends = []
    for b in breakdown(subject_rows, lambda r: r.subject, with_level=True):
        attempted = b.questions - b.unanswered
        trends.append(SubjectTrend(name=b.name, questions=b.questions, attempted=attempted, correct=b.correct,
                                   accuracy=b.accuracy, level=b.level or "too_few"))
    trends.sort(key=lambda t: (t.accuracy is None, -(t.accuracy or 0)))
    percentages = [h.percentage for h in history if h.percentage is not None]
    return Performance(
        attempts=history, subjects=trends, tests_taken=sum(1 for h in history if h.status in engine.FINISHED),
        average_percentage=round(sum(percentages) / len(percentages), 1) if percentages else None,
        best_percentage=max(percentages) if percentages else None)
