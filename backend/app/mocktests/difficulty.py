"""Question difficulty measured from how students did, kept in question_stats.

For every question, over students' FIRST finished attempts of any test it was in (retakes are practice and
would make questions look easier than they are):
  * wrong   = share of the students who answered it that got it wrong        (weight 0.5)
  * skipped = share of the students who opened it that left it unanswered    (weight 0.2)
  * slow    = time spent / time the paper allows per question, halved and capped at 1 (weight 0.3), so taking
              exactly the allowed time counts 0.5 and twice the allowed time or more counts 1.
score = 0.5 wrong + 0.2 skipped + 0.3 slow, from 0 (easiest) to 1 (hardest):
  below EASY_BELOW -> easy, from HARD_FROM -> hard, in between -> medium.
A question needs MIN_SEEN students before it gets a level; until then the author's difficulty is used
(effective_level). Bonus and dropped questions are left out (their marks say nothing about the question).
"""
from collections import defaultdict
from decimal import Decimal
from typing import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Attempt, AttemptResponse, MockTest, MockTestQuestion, Question, QuestionStat
from app.models.enums import AttemptStatus, Difficulty

W_WRONG, W_SKIPPED, W_SLOW = 0.5, 0.2, 0.3
EASY_BELOW, HARD_FROM = 0.35, 0.60
MIN_SEEN = 8
LEVELS = ("easy", "medium", "hard")
AUTHOR_LEVEL = {Difficulty.EASY: "easy", Difficulty.MODERATE: "medium", Difficulty.DIFFICULT: "hard"}
FINISHED = (AttemptStatus.SUBMITTED, AttemptStatus.AUTO_SUBMITTED)
REMOVED = ("bonus", "drop")


def score_of(seen: int, answered: int, correct: int, time_seconds: int, allowance_seconds: int) -> float | None:
    if not seen:
        return None
    wrong = 1 - correct / answered if answered else 1.0
    skipped = 1 - answered / seen
    slow = min(1.0, (time_seconds / allowance_seconds) / 2) if allowance_seconds else 0.5
    return round(W_WRONG * wrong + W_SKIPPED * skipped + W_SLOW * slow, 3)


def level_of(score: float | None, seen: int) -> str | None:
    if score is None or seen < MIN_SEEN:
        return None
    return "easy" if score < EASY_BELOW else "hard" if score >= HARD_FROM else "medium"


def refresh(db: Session, question_ids: Iterable[int] | None = None) -> int:
    """Recompute the stats of these questions (all questions when None). Returns how many were updated."""
    ids = None if question_ids is None else sorted(set(question_ids))
    if ids == []:
        return 0
    # Time each paper allows per question: its length over its number of questions.
    per_test = dict(db.execute(select(MockTestQuestion.mock_test_id, func.count(MockTestQuestion.id))
                               .group_by(MockTestQuestion.mock_test_id)).all())
    durations = dict(db.execute(select(MockTest.id, MockTest.duration_minutes)).all())
    query = (select(MockTestQuestion.question_id, MockTestQuestion.mock_test_id, AttemptResponse.selected_positions,
                    AttemptResponse.nat_value, AttemptResponse.is_correct, AttemptResponse.time_spent_seconds)
             .join(AttemptResponse, AttemptResponse.mock_test_question_id == MockTestQuestion.id)
             .join(Attempt, Attempt.id == AttemptResponse.attempt_id)
             .where(Attempt.attempt_number == 1, Attempt.status.in_(FINISHED),
                    MockTestQuestion.removal.is_(None) | MockTestQuestion.removal.not_in(REMOVED)))
    if ids is not None:
        query = query.where(MockTestQuestion.question_id.in_(ids))
    totals: dict[int, list[int]] = defaultdict(lambda: [0, 0, 0, 0, 0])
    for qid, test_id, selected, nat, right, spent in db.execute(query):
        answered = (bool(selected) or nat is not None) and right is not None  # None: chose "not attempted"
        if not answered and not spent:
            continue  # never really opened
        t = totals[qid]
        t[0] += 1
        t[1] += answered
        t[2] += bool(right) and answered
        t[3] += spent or 0
        n = per_test.get(test_id) or 1
        t[4] += round((durations.get(test_id) or 0) * 60 / n)
    existing = {s.question_id: s for s in db.scalars(
        select(QuestionStat) if ids is None else select(QuestionStat).where(QuestionStat.question_id.in_(ids)))}
    for qid in (ids if ids is not None else set(totals) | set(existing)):
        seen, answered, correct, spent, allowance = totals.get(qid, [0, 0, 0, 0, 0])
        stat = existing.get(qid)
        if stat is None:
            if not seen:
                continue
            stat = QuestionStat(question_id=qid)
            db.add(stat)
        score = score_of(seen, answered, correct, spent, allowance)
        stat.seen, stat.answered, stat.correct = seen, answered, correct
        stat.time_seconds, stat.allowance_seconds = spent, allowance
        stat.score = Decimal(str(score)) if score is not None else None
        stat.level = level_of(score, seen)
    db.flush()
    return len(totals)


def refresh_for_test(db: Session, mock_test_id: int) -> None:
    refresh(db, db.scalars(select(MockTestQuestion.question_id).where(MockTestQuestion.mock_test_id == mock_test_id)))


def effective_levels(db: Session, question_ids: Iterable[int] | None = None) -> dict[int, tuple[str, str]]:
    """question id -> (easy | medium | hard, "students" when measured from attempts, else "author")."""
    q = select(Question.id, Question.difficulty, QuestionStat.level).outerjoin(
        QuestionStat, QuestionStat.question_id == Question.id)
    if question_ids is not None:
        q = q.where(Question.id.in_(list(question_ids)))
    return {qid: ((measured, "students") if measured else (AUTHOR_LEVEL.get(author, "medium"), "author"))
            for qid, author, measured in db.execute(q)}


if __name__ == "__main__":  # python -m app.mocktests.difficulty : recompute every question
    from collections import Counter

    from app.core.db import SessionLocal

    with SessionLocal() as session:
        n = refresh(session)
        session.commit()
        print(f"{n} questions with attempts;", dict(Counter(
            session.scalars(select(QuestionStat.level)).all())))
