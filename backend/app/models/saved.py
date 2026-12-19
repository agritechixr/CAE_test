"""Questions a student saved ("bookmarked") from the review of their own finished test."""
import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, int_pk


class SavedQuestion(Base):
    __tablename__ = "saved_questions"
    __table_args__ = (UniqueConstraint("user_id", "mock_test_question_id"),)

    id: Mapped[int_pk]
    user_id: Mapped[uuid.UUID] = mapped_column(index=True)  # CSV user id
    # The question as frozen in the test the student took: what they saw, with its answer and solution.
    mock_test_question_id: Mapped[int] = mapped_column(ForeignKey("mock_test_questions.id", ondelete="CASCADE"))
    attempt_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("attempts.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
