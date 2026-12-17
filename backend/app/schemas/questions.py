"""Request and response models for the admin question bank."""
import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import Difficulty, DocumentKind, QuestionSource, QuestionStatus, QuestionType
from app.questions.codes import CODE_PATTERN

MAX_OPTIONS = 8


class OptionIn(BaseModel):
    content: str = Field(max_length=5000)
    is_correct: bool = False


class QuestionIn(BaseModel):
    """A question as written by an admin or read from an import file.

    Structural rules (options, correct answers, NAT range, topic belongs to
    subject...) are checked in app.questions.validation so that the API and
    the importer report the same errors.
    """

    type: QuestionType
    stem: str = Field(max_length=20000)
    options: list[OptionIn] = Field(default_factory=list, max_length=MAX_OPTIONS)
    nat_answer_min: Decimal | None = None
    nat_answer_max: Decimal | None = None
    nat_unit: str | None = Field(default=None, max_length=40)
    solution: str | None = Field(default=None, max_length=20000)
    difficulty: Difficulty = Difficulty.MODERATE
    default_marks: Decimal = Field(default=Decimal("1"), gt=0, le=100)
    # Theory or numerical (needs a calculation). None: worked out from the question (NAT is always numerical).
    is_numerical: bool | None = None
    subject_id: int
    topic_id: int | None = None
    exam_codes: list[str] = Field(default_factory=list, max_length=20)
    source: QuestionSource = QuestionSource.ORIGINAL
    pyq_exam_code: str | None = None
    pyq_year: int | None = None
    pyq_reference: str | None = Field(default=None, max_length=200)
    # Optional own ID (e.g. AG-SWC-0001); generated when missing. Fixed once the question exists.
    code: str | None = Field(default=None, pattern=CODE_PATTERN)
    source_document_id: uuid.UUID | None = None
    source_page: int | None = Field(default=None, ge=1, le=5000)
    change_note: str | None = Field(default=None, max_length=500)

    @field_validator("exam_codes")
    @classmethod
    def _codes(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(c.strip().upper() for c in v if c.strip()))

    @field_validator("code", mode="before")
    @classmethod
    def _code(cls, v: str | None) -> str | None:
        return v.strip().upper() or None if isinstance(v, str) else v

    @field_validator("pyq_exam_code")
    @classmethod
    def _pyq_code(cls, v: str | None) -> str | None:
        return v.strip().upper() or None if v else None

    @field_validator("nat_unit", "solution", "pyq_reference", "change_note")
    @classmethod
    def _blank_is_none(cls, v: str | None) -> str | None:
        return v.strip() or None if v is not None else None


class OptionOut(BaseModel):
    position: int
    content: str
    is_correct: bool


class QuestionSummary(BaseModel):
    public_id: uuid.UUID
    code: str
    type: QuestionType
    stem: str
    difficulty: Difficulty
    is_numerical: bool
    status: QuestionStatus
    source: QuestionSource
    subject_id: int
    subject_name: str
    topic_id: int | None
    topic_name: str | None
    exam_codes: list[str]
    version: int
    updated_at: datetime
    checked_at: datetime | None = None


class QuestionOut(QuestionSummary):
    options: list[OptionOut]
    nat_answer_min: Decimal | None
    nat_answer_max: Decimal | None
    nat_unit: str | None
    solution: str | None
    default_marks: Decimal
    pyq_exam_code: str | None
    pyq_year: int | None
    pyq_reference: str | None
    source_document_id: uuid.UUID | None
    source_document_title: str | None
    source_page: int | None
    review_note: str | None
    created_by_id: uuid.UUID | None
    reviewed_by_id: uuid.UUID | None
    published_at: datetime | None
    created_at: datetime
    warnings: list[str] = []


class QuestionPage(BaseModel):
    items: list[QuestionSummary]
    total: int
    page: int
    page_size: int
    status_counts: dict[str, int]
    checked: int = 0  # of the questions matching the other filters, how many an admin has checked
    matching: int = 0  # questions matching the other filters (checked or not)


class StatusChangeIn(BaseModel):
    action: str = Field(pattern=r"^(submit|publish|reject|archive|restore)$")
    note: str | None = Field(default=None, max_length=1000)


class RevisionOut(BaseModel):
    version: int
    change_note: str | None
    changed_by_id: uuid.UUID | None
    created_at: datetime
    snapshot: dict


class MediaOut(BaseModel):
    url: str
    content_type: str
    size_bytes: int
    markdown: str


class ImportRowError(BaseModel):
    row: int
    messages: list[str]


class ImportResult(BaseModel):
    file_name: str
    rows: int
    valid: int
    errors: list[ImportRowError]
    warnings: list[ImportRowError]
    created: int
    dry_run: bool


# ---- documents ----

class DocumentOut(BaseModel):
    public_id: uuid.UUID
    title: str
    kind: DocumentKind
    exam_code: str | None
    subject_code: str | None
    year: int | None
    paper: str | None
    notes: str | None
    original_filename: str
    content_type: str
    size_bytes: int
    page_count: int | None
    question_count: int
    created_at: datetime
    last_extracted_at: datetime | None


class DocumentUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=300)
    kind: DocumentKind | None = None
    exam_code: str | None = None
    subject_code: str | None = None
    year: int | None = Field(default=None, ge=1980, le=2100)
    paper: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=5000)


class CandidateOption(BaseModel):
    key: str
    text: str


class Candidate(BaseModel):
    number: int
    page: int
    question: str
    options: list[CandidateOption]
    correct_answer: list[str]
    explanation: str
    warnings: list[str]


class ExtractionOut(BaseModel):
    document: DocumentOut
    pages: int
    candidates: list[Candidate]
    notes: list[str]
