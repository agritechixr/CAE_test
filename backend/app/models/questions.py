"""Question bank.

Stems, options and solutions are Markdown with LaTeX ($...$ / $$...$$) and may
reference images from question_media by URL.

Author, reviewer and uploader ids are user ids from the CSV user store
(backend/data/users.csv), so they carry no foreign key to the `users` table.
"""
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, Boolean, CheckConstraint, ForeignKey, Numeric, String, Text, UniqueConstraint, false, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, int_pk, str_enum
from app.models.enums import Difficulty, QuestionSource, QuestionStatus, QuestionType


class Question(TimestampMixin, Base):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint(
            "type != 'NAT' OR (nat_answer_min IS NOT NULL AND nat_answer_max IS NOT NULL "
            "AND nat_answer_min <= nat_answer_max)",
            name="nat_answer_range",
        ),
        CheckConstraint(
            "source != 'previous_year' OR (pyq_examination_id IS NOT NULL AND pyq_year IS NOT NULL)",
            name="pyq_details",
        ),
    )

    id: Mapped[int_pk]
    public_id: Mapped[uuid.UUID] = mapped_column(unique=True, default=uuid.uuid4)
    # Readable ID, e.g. AG-SWCE-0001. Given once and never changed.
    code: Mapped[str] = mapped_column(String(40), unique=True)
    type: Mapped[QuestionType] = mapped_column(str_enum(QuestionType, "question_type"))
    stem: Mapped[str] = mapped_column(Text)
    solution: Mapped[str | None] = mapped_column(Text)
    nat_answer_min: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    nat_answer_max: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    nat_unit: Mapped[str | None] = mapped_column(String(40))
    difficulty: Mapped[Difficulty] = mapped_column(str_enum(Difficulty, "difficulty"), default=Difficulty.MODERATE)
    default_marks: Mapped[Decimal] = mapped_column(default=Decimal("1"))
    # Needs a calculation (numerical) rather than recall or reasoning (theory); see app/questions/nature.py.
    is_numerical: Mapped[bool] = mapped_column(default=False, server_default=false(), index=True)

    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"), index=True)
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"), index=True)

    status: Mapped[QuestionStatus] = mapped_column(
        str_enum(QuestionStatus, "question_status"), default=QuestionStatus.DRAFT, index=True
    )
    source: Mapped[QuestionSource] = mapped_column(
        str_enum(QuestionSource, "question_source"), default=QuestionSource.ORIGINAL
    )
    pyq_examination_id: Mapped[int | None] = mapped_column(ForeignKey("examinations.id"))
    pyq_year: Mapped[int | None]
    pyq_reference: Mapped[str | None] = mapped_column(String(200))  # e.g. "GATE AG 2023, Q.34"
    # The paper or notes this question came from, and the page (for checking against the original).
    source_document_id: Mapped[int | None] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"), index=True)
    source_page: Mapped[int | None]

    version: Mapped[int] = mapped_column(default=1)
    created_by_id: Mapped[uuid.UUID | None]
    reviewed_by_id: Mapped[uuid.UUID | None]
    published_at: Mapped[datetime | None]
    # An admin went through the question on the Check questions screen and found it correct
    # (or corrected it there). Cleared again when the question is edited elsewhere.
    checked_at: Mapped[datetime | None] = mapped_column(index=True)
    checked_by_id: Mapped[uuid.UUID | None]
    review_note: Mapped[str | None] = mapped_column(Text)  # why a reviewer sent it back
    # Hindi medium: {"stem", "options": [...], "solution"?}; English stays the reference text.
    hindi: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    # Theory questions: one short line per option (what it means, why it is right or wrong), in option order;
    # an entry may be null. Shown only on the result page. Loaded by app/questions/option_notes.py.
    option_notes: Mapped[list[str | None] | None] = mapped_column(JSON)

    options: Mapped[list["QuestionOption"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", order_by="QuestionOption.position"
    )
    exam_links: Mapped[list["QuestionExamination"]] = relationship(cascade="all, delete-orphan")


class QuestionOption(Base):
    __tablename__ = "question_options"
    __table_args__ = (UniqueConstraint("question_id", "position"),)

    id: Mapped[int_pk]
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    position: Mapped[int]  # 0 -> (A), 1 -> (B) ...
    content: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)

    question: Mapped[Question] = relationship(back_populates="options")


class QuestionExamination(Base):
    """Which examinations a question is relevant to."""

    __tablename__ = "question_examinations"
    __table_args__ = (UniqueConstraint("question_id", "examination_id"),)

    id: Mapped[int_pk]
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    examination_id: Mapped[int] = mapped_column(ForeignKey("examinations.id", ondelete="CASCADE"), index=True)


class QuestionMedia(Base):
    __tablename__ = "question_media"

    id: Mapped[int_pk]
    question_id: Mapped[int | None] = mapped_column(ForeignKey("questions.id", ondelete="SET NULL"), index=True)
    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    content_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int]
    alt_text: Mapped[str | None] = mapped_column(String(500))
    uploaded_by_id: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class QuestionRevision(Base):
    """Full snapshot of a question each time it is saved (audit of edits)."""

    __tablename__ = "question_revisions"
    __table_args__ = (UniqueConstraint("question_id", "version"),)

    id: Mapped[int_pk]
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    version: Mapped[int]
    snapshot: Mapped[dict[str, Any]]
    change_note: Mapped[str | None] = mapped_column(String(500))
    changed_by_id: Mapped[uuid.UUID | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
