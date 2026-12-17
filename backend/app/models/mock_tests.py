"""Mock tests, their sections and the questions placed in them."""
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, int_pk, str_enum
from app.models.catalog import MarkingScheme
from app.models.enums import MockTestKind, PublishStatus
from app.models.questions import Question


class MockTest(TimestampMixin, Base):
    __tablename__ = "mock_tests"

    id: Mapped[int_pk]
    slug: Mapped[str] = mapped_column(String(160), unique=True)
    title: Mapped[str] = mapped_column(String(300))
    examination_id: Mapped[int] = mapped_column(ForeignKey("examinations.id"), index=True)
    exam_pattern_id: Mapped[int | None] = mapped_column(ForeignKey("exam_patterns.id"))
    kind: Mapped[MockTestKind] = mapped_column(str_enum(MockTestKind, "mock_test_kind"))
    # Narrower scope for subject-wise / topic-wise tests.
    subject_id: Mapped[int | None] = mapped_column(ForeignKey("subjects.id"))
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"))
    pyq_year: Mapped[int | None]
    # Which paper of the exam a previous-year test is, e.g. "Agronomy" for ICAR AIEEA PG,
    # which sets one paper per subject. Lists group previous-year tests by it.
    paper: Mapped[str | None] = mapped_column(String(120))

    duration_minutes: Mapped[int]
    instructions: Mapped[str | None] = mapped_column(Text)
    status: Mapped[PublishStatus] = mapped_column(
        str_enum(PublishStatus, "publish_status"), default=PublishStatus.DRAFT
    )
    is_free: Mapped[bool] = mapped_column(Boolean, default=False)
    # Students can start the test from release_at; answer keys and solutions
    # are never sent to clients before answer_key_release_at.
    release_at: Mapped[datetime | None]
    answer_key_release_at: Mapped[datetime | None]
    published_at: Mapped[datetime | None]
    created_by_id: Mapped[uuid.UUID | None]  # CSV user id
    # A free demo: a few questions of another (usually paid) test, built by app.mocktests.demo.
    demo_of_id: Mapped[int | None] = mapped_column(
        ForeignKey("mock_tests.id", ondelete="CASCADE"), unique=True, index=True)

    sections: Mapped[list["MockTestSection"]] = relationship(
        back_populates="mock_test", cascade="all, delete-orphan", order_by="MockTestSection.position"
    )


class MockTestSection(Base):
    __tablename__ = "mock_test_sections"
    __table_args__ = (UniqueConstraint("mock_test_id", "position"),)

    id: Mapped[int_pk]
    mock_test_id: Mapped[int] = mapped_column(ForeignKey("mock_tests.id", ondelete="CASCADE"))
    position: Mapped[int]
    name: Mapped[str] = mapped_column(String(200))
    marking_scheme_id: Mapped[int] = mapped_column(ForeignKey("marking_schemes.id"))
    # Optional per-section timer (some exams lock sections); NULL = shared test timer.
    duration_minutes: Mapped[int | None]

    mock_test: Mapped[MockTest] = relationship(back_populates="sections")
    marking_scheme: Mapped[MarkingScheme] = relationship()
    questions: Mapped[list["MockTestQuestion"]] = relationship(
        back_populates="section", cascade="all, delete-orphan", order_by="MockTestQuestion.position"
    )


class MockTestQuestion(Base):
    __tablename__ = "mock_test_questions"
    __table_args__ = (
        UniqueConstraint("mock_test_id", "question_id"),
        UniqueConstraint("section_id", "position"),
    )

    id: Mapped[int_pk]
    mock_test_id: Mapped[int] = mapped_column(ForeignKey("mock_tests.id", ondelete="CASCADE"), index=True)
    section_id: Mapped[int] = mapped_column(ForeignKey("mock_test_sections.id", ondelete="CASCADE"))
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    position: Mapped[int]
    marks: Mapped[Decimal]
    # Overrides the section marking scheme for this one question when set.
    negative_marks_override: Mapped[Decimal | None]
    # Frozen copy of the question (text, options, answer, solution, subject, topic) taken when the
    # test is published. Students are served it and it is marked against it, so later edits to the
    # question bank never change a test that students have taken.
    snapshot: Mapped[dict[str, Any] | None]
    # Set by an admin when the question turns out to be faulty after students took the test:
    # "drop" takes it out of the paper and the marking, "bonus" gives everyone its full marks.
    removal: Mapped[str | None] = mapped_column(String(8))
    removed_at: Mapped[datetime | None]
    removed_note: Mapped[str | None] = mapped_column(Text)

    section: Mapped[MockTestSection] = relationship(back_populates="questions")
    question: Mapped[Question] = relationship()
