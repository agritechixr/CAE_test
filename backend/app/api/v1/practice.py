"""Saved questions (bookmarks from a finished test's review) and the free daily quiz."""
import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import practice
from app.auth.csv_store import UserRecord
from app.auth.deps import get_current_user
from app.core.db import get_db
from app.mocktests import engine
from app.mocktests.analytics import ExamLabels
from app.models import Examination, MockTest, MockTestQuestion, SavedQuestion
from app.schemas.mocktests import PaperOption
from app.schemas.practice import (
    DailyQuiz, QuizAnswer, QuizAnswerIn, QuizQuestion, QuizResult, SavedItem, SavedPage,
)

router = APIRouter(tags=["practice"])
PAGE_SIZE = 20


# ---------------- saved questions ----------------

def _question_of_attempt(db: Session, attempt_id: uuid.UUID, mq_id: int, user: UserRecord):
    attempt = engine.get_attempt(db, attempt_id, user.id)
    if attempt.status not in engine.FINISHED:
        raise HTTPException(409, "Questions can be saved once the test is submitted.")
    test = db.get(MockTest, attempt.mock_test_id)
    if not engine.answers_released(test):
        raise HTTPException(409, "Questions can be saved once the answers are released.")
    mq = db.get(MockTestQuestion, mq_id)
    if mq is None or mq.mock_test_id != test.id or mq.snapshot is None:
        raise HTTPException(404, "Question not found in this test.")
    return attempt, mq


@router.get("/attempts/{attempt_id}/saved", response_model=list[int])
def saved_in_attempt(attempt_id: uuid.UUID, user: UserRecord = Depends(get_current_user),
                     db: Session = Depends(get_db)):
    """Which questions of this test the student has saved (to show filled stars)."""
    attempt = engine.get_attempt(db, attempt_id, user.id)
    return list(db.scalars(
        select(SavedQuestion.mock_test_question_id).join(MockTestQuestion)
        .where(SavedQuestion.user_id == uuid.UUID(user.id), MockTestQuestion.mock_test_id == attempt.mock_test_id)))


@router.put("/attempts/{attempt_id}/questions/{mq_id}/saved", status_code=status.HTTP_204_NO_CONTENT)
def save_question(attempt_id: uuid.UUID, mq_id: int, user: UserRecord = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    attempt, mq = _question_of_attempt(db, attempt_id, mq_id, user)
    uid = uuid.UUID(user.id)
    if db.scalar(select(SavedQuestion.id).where(SavedQuestion.user_id == uid,
                                                SavedQuestion.mock_test_question_id == mq.id)) is None:
        db.add(SavedQuestion(user_id=uid, mock_test_question_id=mq.id, attempt_id=attempt.id))
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/attempts/{attempt_id}/questions/{mq_id}/saved", status_code=status.HTTP_204_NO_CONTENT)
def unsave_question(attempt_id: uuid.UUID, mq_id: int, user: UserRecord = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    engine.get_attempt(db, attempt_id, user.id)
    row = db.scalar(select(SavedQuestion).where(SavedQuestion.user_id == uuid.UUID(user.id),
                                                SavedQuestion.mock_test_question_id == mq_id))
    if row is not None:
        db.delete(row)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/me/saved/{saved_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_saved(saved_id: int, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(SavedQuestion, saved_id)
    if row is None or str(row.user_id) != user.id:
        raise HTTPException(404, "Saved question not found.")
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/saved", response_model=SavedPage)
def my_saved(subject: str | None = None, page: int = Query(1, ge=1),
             user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(SavedQuestion, MockTestQuestion, MockTest, Examination)
        .join(MockTestQuestion, MockTestQuestion.id == SavedQuestion.mock_test_question_id)
        .join(MockTest, MockTest.id == MockTestQuestion.mock_test_id)
        .join(Examination, Examination.id == MockTest.examination_id)
        .where(SavedQuestion.user_id == uuid.UUID(user.id))
        .order_by(SavedQuestion.created_at.desc(), SavedQuestion.id.desc())).all()
    labels = ExamLabels(db)
    items: list[SavedItem] = []
    counts: dict[str, int] = {}
    for saved, mq, test, exam in rows:
        snap = mq.snapshot or {}
        subj, topic = labels.names(test.examination_id, snap)
        counts[subj or "Other"] = counts.get(subj or "Other", 0) + 1
        if subject and (subj or "Other") != subject:
            continue
        options = snap.get("options", [])
        items.append(SavedItem(
            id=saved.id, saved_at=saved.created_at, attempt_id=saved.attempt_id, test_title=test.title,
            exam_name=exam.short_name, subject=subj, topic=topic, type=snap.get("type", "MCQ"),
            stem=snap.get("stem", ""),
            options=[PaperOption(position=i, content=o["content"]) for i, o in enumerate(options)],
            correct_positions=[i for i, o in enumerate(options) if o.get("is_correct")],
            nat_answer_min=snap.get("nat_min"), nat_answer_max=snap.get("nat_max"), nat_unit=snap.get("nat_unit"),
            solution=snap.get("solution")))
    start = (page - 1) * PAGE_SIZE
    return SavedPage(items=items[start:start + PAGE_SIZE], total=len(items), subjects=counts)


# ---------------- daily quiz (public) ----------------

def _quiz_day(day: date | None) -> date:
    """Today, or one of the last few days (the quiz page keeps them to try again)."""
    today = practice.today()
    if day is None:
        return today
    if not today - timedelta(days=practice.KEEP_DAYS) <= day <= today:
        raise HTTPException(404, f"Only the quizzes of the last {practice.KEEP_DAYS} days are kept.")
    return day


@router.get("/daily-quiz/days", response_model=list[date])
def quiz_days():
    """Today first, then the earlier days that are kept."""
    today = practice.today()
    return [today - timedelta(days=n) for n in range(practice.KEEP_DAYS + 1)]


@router.get("/daily-quiz", response_model=DailyQuiz)
def daily_quiz(day: date | None = Query(None, alias="date"), db: Session = Depends(get_db)):
    day = _quiz_day(day)
    return DailyQuiz(date=day, questions=[
        QuizQuestion(id=q.public_id, exam=practice.exam_label(db, q), stem=q.stem,
                     options=[PaperOption(position=o.position, content=o.content) for o in q.options])
        for q in practice.questions_for(db, day)])


@router.post("/daily-quiz/answers", response_model=QuizResult)
def check_daily_quiz(body: QuizAnswerIn, db: Session = Depends(get_db)):
    """Answers and solutions for today's quiz or one of the kept earlier days."""
    try:
        _quiz_day(body.date)
    except HTTPException:
        raise HTTPException(409, "This quiz is no longer kept. Refresh the page for today's questions.") from None
    out: list[QuizAnswer] = []
    for q in practice.questions_for(db, body.date):
        correct = next((o.position for o in q.options if o.is_correct), 0)
        chosen = body.answers.get(q.public_id)
        out.append(QuizAnswer(id=q.public_id, chosen=chosen, correct_position=correct,
                              correct=chosen == correct, solution=q.solution))
    return QuizResult(date=body.date, score=sum(a.correct for a in out), total=len(out), answers=out)
