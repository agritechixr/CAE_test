"""Student attempts and their per-question responses.

All timing is server-side: started_at / deadline_at come from the database
clock, never from the browser.
"""
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Boolean, ForeignKey, Index, Numeric, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, int_pk, str_enum, uuid_pk
from app.models.enums import AttemptStatus


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (
        # At most one running attempt per student per test.
        Index(
            "uq_attempts_one_in_progress",
            "user_id",
            "mock_test_id",
            unique=True,
            postgresql_where=text("status = 'in_progress'"),
            sqlite_where=text("status = 'in_progress'"),
        ),
    )

    id: Mapped[uuid_pk]
    user_id: Mapped[uuid.UUID] = mapped_column(index=True)  # CSV user id
    # 1 for the student's first attempt at this test: only first attempts are ranked.
    attempt_number: Mapped[int] = mapped_column(default=1)
    mock_test_id: Mapped[int] = mapped_column(ForeignKey("mock_tests.id"), index=True)
    status: Mapped[AttemptStatus] = mapped_column(
        str_enum(AttemptStatus, "attempt_status"), default=AttemptStatus.IN_PROGRESS
    )
    started_at: Mapped[datetime] = mapped_column(server_default=func.now())
    deadline_at: Mapped[datetime]
    submitted_at: Mapped[datetime | None]
    last_activity_at: Mapped[datetime | None]
    # Separately timed tests only: {"starts": [ISO time each section began, in order]}. The last entry is the
    # section now open; earlier sections are closed for good.
    section_progress: Mapped[dict[str, Any] | None]
    # Paused by the student: the clock (deadline_at and the section clocks) stands still from paused_at; resuming
    # moves the deadlines on by the time paused. paused_seconds is the total paused time, left out of time taken.
    paused_at: Mapped[datetime | None]
    paused_seconds: Mapped[int] = mapped_column(default=0, server_default="0")
    pause_count: Mapped[int] = mapped_column(default=0, server_default="0")  # pauses used (engine.MAX_PAUSES)

    # Filled in by evaluation.
    evaluated_at: Mapped[datetime | None]
    score: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    max_score: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    correct_count: Mapped[int | None]
    incorrect_count: Mapped[int | None]
    unanswered_count: Mapped[int | None]
    section_scores: Mapped[dict[str, Any] | None]
    client_info: Mapped[dict[str, Any] | None]

    responses: Mapped[list["AttemptResponse"]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan"
    )


class AttemptResponse(Base):
    __tablename__ = "attempt_responses"
    __table_args__ = (UniqueConstraint("attempt_id", "mock_test_question_id"),)

    id: Mapped[int_pk]
    attempt_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("attempts.id", ondelete="CASCADE"))
    mock_test_question_id: Mapped[int] = mapped_column(ForeignKey("mock_test_questions.id"))
    # Chosen options by position in the test's question snapshot (0 = A, 1 = B, ...).
    selected_positions: Mapped[list[Any] | None]
    nat_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    marked_for_review: Mapped[bool] = mapped_column(Boolean, default=False)
    visited: Mapped[bool] = mapped_column(Boolean, default=False)
    time_spent_seconds: Mapped[int] = mapped_column(default=0)
    # Monotonic counter from the client; autosaves with a lower value are
    # ignored so out-of-order retries after a disconnect cannot overwrite newer answers.
    client_seq: Mapped[int] = mapped_column(default=0)
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())

    is_correct: Mapped[bool | None]
    marks_awarded: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))

    attempt: Mapped[Attempt] = relationship(back_populates="responses")
