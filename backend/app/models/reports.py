"""Students' reports of a problem with a question (unclear, wrong option, wrong answer).

A report names the question in the bank and, when made from a test, the test, the attempt
and the question's number in it. One report per student per question: reporting again
updates it and opens it again. Reporter and resolver ids are CSV user ids (no foreign key).
"""
import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, int_pk, str_enum
from app.models.enums import ReportReason, ReportStatus


class QuestionReport(Base):
    __tablename__ = "question_reports"
    __table_args__ = (UniqueConstraint("question_id", "user_id"),)

    id: Mapped[int_pk]
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    mock_test_id: Mapped[int | None] = mapped_column(ForeignKey("mock_tests.id", ondelete="SET NULL"))
    attempt_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("attempts.id", ondelete="SET NULL"))
    question_number: Mapped[int | None]  # its number in that test
    user_id: Mapped[uuid.UUID] = mapped_column(index=True)
    reason: Mapped[ReportReason] = mapped_column(str_enum(ReportReason, "report_reason"))
    comment: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ReportStatus] = mapped_column(str_enum(ReportStatus, "report_status"),
                                                 default=ReportStatus.OPEN, index=True)
    admin_reply: Mapped[str | None] = mapped_column(Text)  # shown to the student
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    resolved_at: Mapped[datetime | None]
    resolved_by: Mapped[uuid.UUID | None]
