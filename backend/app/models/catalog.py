"""Examinations, patterns, marking schemes and the syllabus tree.

Everything that differs between GATE AG, ICAR, BPSC, state exams etc. lives in
data here (patterns, marking rules, subject weightage) rather than in code.
"""
from decimal import Decimal
from typing import Any

from sqlalchemy import Boolean, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, int_pk


class ExamCategory(TimestampMixin, Base):
    """Group of examinations shown together, e.g. General (GATE, ICAR) or State AE (BPSC, RPSC...)."""

    __tablename__ = "exam_categories"

    id: Mapped[int_pk]
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    display_order: Mapped[int] = mapped_column(default=0)

    examinations: Mapped[list["Examination"]] = relationship(
        back_populates="category", order_by="Examination.display_order"
    )


class Examination(TimestampMixin, Base):
    __tablename__ = "examinations"

    id: Mapped[int_pk]
    code: Mapped[str] = mapped_column(String(40), unique=True)  # e.g. GATE_AG
    category_id: Mapped[int | None] = mapped_column(ForeignKey("exam_categories.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    short_name: Mapped[str] = mapped_column(String(60))
    conducting_body: Mapped[str | None] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Changed in the admin catalogue: the seed script then leaves this row alone.
    admin_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    display_order: Mapped[int] = mapped_column(default=0)

    category: Mapped[ExamCategory | None] = relationship(back_populates="examinations")
    patterns: Mapped[list["ExamPattern"]] = relationship(
        back_populates="examination", cascade="all, delete-orphan", order_by="[ExamPattern.effective_from_year, ExamPattern.display_order]"
    )
    subject_links: Mapped[list["ExaminationSubject"]] = relationship(
        back_populates="examination", cascade="all, delete-orphan", order_by="ExaminationSubject.display_order"
    )
    syllabus_documents: Mapped[list["SyllabusDocument"]] = relationship(
        back_populates="examination", cascade="all, delete-orphan", order_by="SyllabusDocument.year.desc()"
    )


class MarkingScheme(TimestampMixin, Base):
    """Reusable marking rules, keyed by question type.

    rules example (GATE):
        {"MCQ": {"negative_fraction": "0.3333"},
         "MSQ": {"negative_fraction": "0", "partial": "none"},
         "NAT": {"negative_fraction": "0"}}
    A rule may instead give an absolute "negative_marks". MSQ "partial" may be
    "none" or "proportional". See app/evaluation/scoring.py.
    """

    __tablename__ = "marking_schemes"

    id: Mapped[int_pk]
    code: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    rules: Mapped[dict[str, Any]]


class ExamPattern(TimestampMixin, Base):
    """Blueprint of one paper of an examination as notified in a given year.

    An examination can have several papers in the same year (e.g. Prelims,
    Mains Paper 1, Mains Paper 2); `name` tells them apart.

    blueprint example:
        {"sections": [{"name": "General Aptitude", "questions": 10, "marks": 15,
                       "subject_codes": ["GA"]}, ...]}
    """

    __tablename__ = "exam_patterns"
    __table_args__ = (UniqueConstraint("examination_id", "effective_from_year", "name"),)

    id: Mapped[int_pk]
    examination_id: Mapped[int] = mapped_column(ForeignKey("examinations.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(200))
    effective_from_year: Mapped[int]
    display_order: Mapped[int] = mapped_column(default=0)
    duration_minutes: Mapped[int]
    total_questions: Mapped[int | None]
    total_marks: Mapped[Decimal | None]
    marking_scheme_id: Mapped[int] = mapped_column(ForeignKey("marking_schemes.id"))
    blueprint: Mapped[dict[str, Any]]
    instructions: Mapped[str | None] = mapped_column(Text)
    # Set only after the pattern is checked against the official notification.
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    source_note: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    examination: Mapped[Examination] = relationship(back_populates="patterns")
    marking_scheme: Mapped[MarkingScheme] = relationship()


class Subject(TimestampMixin, Base):
    """Subjects are shared across examinations (e.g. Farm Machinery appears in all)."""

    __tablename__ = "subjects"

    id: Mapped[int_pk]
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    # Changed in the admin catalogue: the seed script then leaves this row alone.
    admin_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    display_order: Mapped[int] = mapped_column(default=0)

    topics: Mapped[list["Topic"]] = relationship(
        primaryjoin="and_(Subject.id == Topic.subject_id, Topic.parent_id == None)",
        order_by="Topic.display_order",
        viewonly=True,
    )


class ExaminationSubject(Base):
    __tablename__ = "examination_subjects"
    __table_args__ = (UniqueConstraint("examination_id", "subject_id"),)

    id: Mapped[int_pk]
    examination_id: Mapped[int] = mapped_column(ForeignKey("examinations.id", ondelete="CASCADE"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"))
    weightage_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    # General Hindi / General Studies papers: listed after the technical subjects.
    is_general: Mapped[bool] = mapped_column(Boolean, default=False)
    display_order: Mapped[int] = mapped_column(default=0)

    examination: Mapped[Examination] = relationship(back_populates="subject_links")
    subject: Mapped[Subject] = relationship()


class Topic(TimestampMixin, Base):
    """Topic (parent_id NULL) or subtopic (parent_id set)."""

    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("subject_id", "code"),)

    id: Mapped[int_pk]
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    code: Mapped[str] = mapped_column(String(60))
    name: Mapped[str] = mapped_column(String(300))
    # Changed in the admin catalogue: the seed script then leaves this row alone.
    admin_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    display_order: Mapped[int] = mapped_column(default=0)

    subject: Mapped[Subject] = relationship()
    subtopics: Mapped[list["Topic"]] = relationship(order_by="Topic.display_order")


class TopicLink(Base):
    """Syllabus crosswalk: `topic_id` (a state exam's syllabus topic) covers `linked_topic_id`.

    The linked topics belong to the reference syllabus (the GATE AG / ICAR PG subjects). A link to a
    topic covers its subtopics too. Test generation uses the links to draw questions written for any
    exam (previous-year papers of other exams, new questions) into a test, matched by syllabus.
    Rows are rebuilt from app/seed/crosswalk.py by the seed script.
    """

    __tablename__ = "topic_links"
    __table_args__ = (UniqueConstraint("topic_id", "linked_topic_id"),)

    id: Mapped[int_pk]
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    linked_topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)


class SyllabusDocument(TimestampMixin, Base):
    """Official syllabus file for an examination and year (e.g. the GATE AG PDF)."""

    __tablename__ = "syllabus_documents"
    __table_args__ = (UniqueConstraint("examination_id", "url"),)

    id: Mapped[int_pk]
    examination_id: Mapped[int] = mapped_column(ForeignKey("examinations.id", ondelete="CASCADE"))
    year: Mapped[int]
    title: Mapped[str] = mapped_column(String(300))
    # Absolute URL, or a path served by the website (e.g. /syllabus/GATE_AG_2026_Syllabus.pdf).
    url: Mapped[str] = mapped_column(String(500))
    source_note: Mapped[str | None] = mapped_column(Text)

    examination: Mapped[Examination] = relationship(back_populates="syllabus_documents")
