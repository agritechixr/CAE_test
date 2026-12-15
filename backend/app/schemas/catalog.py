from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TopicOut(ORM):
    id: int
    code: str
    name: str
    subtopics: list["TopicOut"] = []


class SubjectOut(ORM):
    id: int
    code: str
    name: str
    description: str | None = None
    topics: list[TopicOut] = []


class ExamSubjectOut(ORM):
    weightage_percent: Decimal | None
    is_general: bool = False
    subject: SubjectOut


class MarkingSchemeOut(ORM):
    code: str
    name: str
    rules: dict[str, Any]


class ExamPatternOut(ORM):
    name: str
    effective_from_year: int
    duration_minutes: int
    total_questions: int | None
    total_marks: Decimal | None
    blueprint: dict[str, Any]
    is_verified: bool
    source_note: str | None
    marking_scheme: MarkingSchemeOut


class SyllabusDocumentOut(ORM):
    year: int
    title: str
    url: str


class ExaminationSummary(ORM):
    code: str
    name: str
    short_name: str
    conducting_body: str | None
    description: str | None


class ExamCategoryRef(ORM):
    code: str
    name: str


class ExamCategoryOut(ExamCategoryRef):
    description: str | None
    examinations: list[ExaminationSummary]


class ExaminationDetail(ExaminationSummary):
    category: ExamCategoryRef | None
    patterns: list[ExamPatternOut]
    subject_links: list[ExamSubjectOut]
    syllabus_documents: list[SyllabusDocumentOut]
