"""Saved questions (bookmarks) and the free daily quiz."""
from datetime import date, datetime
import uuid

from pydantic import BaseModel, Field

from app.schemas.mocktests import PaperOption


class SavedItem(BaseModel):
    id: int
    saved_at: datetime
    attempt_id: uuid.UUID | None
    test_title: str
    exam_name: str
    subject: str | None
    topic: str | None
    type: str
    stem: str
    options: list[PaperOption]
    correct_positions: list[int]
    nat_answer_min: str | None
    nat_answer_max: str | None
    nat_unit: str | None
    solution: str | None


class SavedPage(BaseModel):
    items: list[SavedItem]
    total: int
    subjects: dict[str, int]  # subject -> number saved, for the filter


class QuizQuestion(BaseModel):
    id: uuid.UUID
    exam: str  # e.g. "GATE AG 2019"
    stem: str
    options: list[PaperOption]


class DailyQuiz(BaseModel):
    date: date
    questions: list[QuizQuestion]


class QuizAnswerIn(BaseModel):
    date: date
    answers: dict[uuid.UUID, int | None] = Field(max_length=10)  # question id -> chosen option position


class QuizAnswer(BaseModel):
    id: uuid.UUID
    chosen: int | None
    correct_position: int
    correct: bool
    solution: str | None


class QuizResult(BaseModel):
    date: date
    score: int
    total: int
    answers: list[QuizAnswer]
