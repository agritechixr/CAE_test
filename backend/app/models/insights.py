"""Question difficulty measured from students' attempts, student reviews, and phone (web push) notifications."""
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, BigInteger, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, int_pk


class QuestionStat(Base):
    """How students did on a question, over the first attempts of every test it was in (app/mocktests/difficulty.py).

    level is easy / medium / hard once at least difficulty.MIN_SEEN students have seen the question, else None
    (the author's difficulty is used until then)."""
    __tablename__ = "question_stats"

    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True)
    seen: Mapped[int] = mapped_column(default=0)  # students who opened it
    answered: Mapped[int] = mapped_column(default=0)
    correct: Mapped[int] = mapped_column(default=0)
    time_seconds: Mapped[int] = mapped_column(BigInteger, default=0)  # total time spent on it
    allowance_seconds: Mapped[int] = mapped_column(BigInteger, default=0)  # total time the papers allowed per question
    score: Mapped[Decimal | None] = mapped_column(Numeric(5, 3))  # 0 (easiest) .. 1 (hardest)
    level: Mapped[str | None] = mapped_column(String(10), index=True)
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class Review(Base):
    """A student's review of the site. Shown on the home page only after an admin approves it."""
    __tablename__ = "reviews"

    id: Mapped[int_pk]
    user_id: Mapped[uuid.UUID] = mapped_column(unique=True)  # CSV user id: one review per student
    name: Mapped[str] = mapped_column(String(80))  # "Ravi K."
    exam_code: Mapped[str | None] = mapped_column(String(40))
    rating: Mapped[int]
    text: Mapped[str] = mapped_column(Text)
    tests_taken: Mapped[int] = mapped_column(default=0)  # finished tests when the review was written
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)  # pending | approved | rejected
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    decided_at: Mapped[datetime | None]
    decided_by: Mapped[uuid.UUID | None]


class PushSubscription(Base):
    """A browser or installed app that asked for notifications."""
    __tablename__ = "push_subscriptions"

    id: Mapped[int_pk]
    endpoint: Mapped[str] = mapped_column(Text, unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    user_id: Mapped[uuid.UUID | None]
    exam_codes: Mapped[list[Any] | None] = mapped_column(JSON)  # only these exams' new tests; empty = all exams
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    last_sent_at: Mapped[datetime | None]
    failures: Mapped[int] = mapped_column(default=0)


class PushMessage(Base):
    """A notification waiting to be sent by app.push.send (tests published together go out as one message)."""
    __tablename__ = "push_outbox"

    id: Mapped[int_pk]
    kind: Mapped[str] = mapped_column(String(20))  # test | notice
    exam_code: Mapped[str | None] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str] = mapped_column(String(500), default="/")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
    sent_at: Mapped[datetime | None] = mapped_column(index=True)
    sent_count: Mapped[int] = mapped_column(default=0)
