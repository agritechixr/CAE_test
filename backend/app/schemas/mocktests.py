"""Mock tests (admin), attempts (student) and results."""
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import AttemptStatus, MockTestKind, PublishStatus, QuestionType


# ---------------- admin ----------------

class TestDetailsIn(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    exam_code: str = Field(max_length=40)
    kind: MockTestKind = MockTestKind.FULL_LENGTH
    pattern_id: int | None = None
    subject_code: str | None = Field(default=None, max_length=40)
    topic_id: int | None = None
    pyq_year: int | None = Field(default=None, ge=1980, le=2100)
    paper: str | None = Field(default=None, max_length=120, description=(
        "Previous-year tests: which paper of the exam, e.g. \"Agronomy\" for ICAR PG. Lists group by it."))
    duration_minutes: int = Field(ge=1, le=600)
    instructions: str | None = Field(default=None, max_length=20000)
    is_free: bool = False
    release_at: datetime | None = None
    answer_key_release_at: datetime | None = None

    @field_validator("exam_code", "subject_code")
    @classmethod
    def _upper(cls, v: str | None) -> str | None:
        return v.strip().upper() if v else v


class GenerateIn(BaseModel):
    """Build a draft test from the published question bank."""
    exam_code: str = Field(max_length=40)
    kind: MockTestKind = MockTestKind.FULL_LENGTH
    pattern_id: int | None = None
    subject_code: str | None = Field(default=None, max_length=40)
    topic_id: int | None = None
    pyq_year: int | None = Field(default=None, ge=1980, le=2100)
    paper: str | None = Field(default=None, max_length=120, description=(
        "Previous-year tests: which paper of the exam, e.g. \"Agronomy\" for ICAR PG. Lists group by it."))
    question_count: int | None = Field(default=None, ge=1, le=500, description="For subject/topic-wise tests")
    duration_minutes: int | None = Field(default=None, ge=1, le=600)
    title: str | None = Field(default=None, max_length=300)
    seed: int | None = Field(default=None, description="Same seed, same questions (for repeatable tests)")
    whole_bank: bool = Field(default=True, description=(
        "Draw from the whole published bank (any exam's previous-year papers and new questions), matched to "
        "this exam's syllabus through the crosswalk. False: only questions tagged for this exam."))
    question_types: list[QuestionType] | None = Field(default=None, description=(
        "Only these question types. Default: the types in the exam pattern."))
    avoid_series_id: int | None = Field(default=None, description=(
        "Leave out questions already used in any test of this test series."))
    numerical_percent: int | None = Field(default=None, ge=0, le=100, description=(
        "Share of numerical (calculation) questions; the rest are theory. Default: the exam pattern's share."))
    use_weightage: bool = Field(default=True, description=(
        "Full-length tests: give each subject its share of a section from the subject weightage "
        "(the exam's, or `weightage` below). False: spread questions evenly over the subjects."))
    weightage: dict[str, float] | None = Field(default=None, description=(
        "Subject code -> percent of the whole paper's marks, instead of the exam's weightage. "
        "Subjects left out share what is left of their section evenly."))
    difficulty_mix: dict[str, int] | None = Field(default=None, description=(
        "Percent of easy, medium and hard questions, e.g. {\"easy\": 30, \"medium\": 50, \"hard\": 20} (adds up to "
        "100). Levels come from how students did (app/mocktests/difficulty.py), else the author's difficulty. "
        "Default: the exam pattern's difficulty_mix, if it has one; else any mix."))
    use_pattern_mix: bool = Field(default=True, description=(
        "When numerical_percent is not given, follow the pattern's theory/numerical share (if it has one). "
        "False: any mix."))

    @field_validator("exam_code", "subject_code")
    @classmethod
    def _upper(cls, v: str | None) -> str | None:
        return v.strip().upper() if v else v

    @field_validator("difficulty_mix")
    @classmethod
    def _levels(cls, v: dict[str, int] | None) -> dict[str, int] | None:
        if not v:
            return None
        v = {k.strip().lower(): int(n) for k, n in v.items() if int(n)}
        if set(v) - {"easy", "medium", "hard"} or any(n < 0 for n in v.values()) or sum(v.values()) != 100:
            raise ValueError("difficulty_mix: give easy, medium and hard percentages that add up to 100.")
        return v


class SectionQuestionIn(BaseModel):
    question_id: uuid.UUID
    marks: Decimal = Field(gt=0, le=100)
    negative_marks_override: Decimal | None = Field(default=None, ge=0, le=100)


class SectionIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    marking_scheme_code: str = Field(max_length=60)
    # Own timer for this section (each section then has its own time bank). Left out = keep what the section had.
    duration_minutes: int | None = Field(default=None, ge=1, le=600)
    questions: list[SectionQuestionIn] = Field(default_factory=list, max_length=500)


class SectionsIn(BaseModel):
    sections: list[SectionIn] = Field(min_length=1, max_length=20)


class TestActionIn(BaseModel):
    action: Literal["publish", "unpublish", "archive"]


class AdminTestQuestion(BaseModel):
    question_id: uuid.UUID
    code: str
    type: QuestionType
    stem: str
    subject_name: str
    topic_name: str | None
    question_status: str
    is_numerical: bool = False
    marks: Decimal
    negative_marks_override: Decimal | None


class AdminSection(BaseModel):
    name: str
    marking_scheme_code: str
    marking_scheme_name: str
    duration_minutes: int | None = None
    questions: list[AdminTestQuestion]
    total_marks: Decimal


class AdminTestSummary(BaseModel):
    id: int
    slug: str
    title: str
    exam_code: str
    exam_name: str
    kind: MockTestKind
    status: PublishStatus
    is_free: bool
    duration_minutes: int
    question_count: int
    total_marks: Decimal
    attempt_count: int
    release_at: datetime | None
    answer_key_release_at: datetime | None
    updated_at: datetime
    demo_of_id: int | None = None  # this is the free demo of that test
    demo_id: int | None = None  # its free demo


class AdminTest(AdminTestSummary):
    pattern_id: int | None
    subject_code: str | None
    topic_id: int | None
    pyq_year: int | None
    paper: str | None = None
    instructions: str | None
    published_at: datetime | None
    sections: list[AdminSection]
    warnings: list[str] = []


class MarkingSchemeOut(BaseModel):
    code: str
    name: str
    rules: dict


class PatternOut(BaseModel):
    id: int
    exam_code: str
    name: str
    effective_from_year: int
    duration_minutes: int
    total_questions: int | None
    total_marks: Decimal | None
    marking_scheme_code: str
    is_verified: bool


# ---------------- student ----------------

class UnlockOption(BaseModel):
    slug: str
    title: str
    price_paise: int
    is_free: bool


class DemoInfo(BaseModel):
    """The free demo of a full test, or (on a demo) the full test it comes from."""
    slug: str
    title: str
    question_count: int
    duration_minutes: int


class TestCard(BaseModel):
    slug: str
    title: str
    exam_code: str
    exam_name: str
    kind: MockTestKind
    is_free: bool
    duration_minutes: int
    question_count: int
    total_marks: Decimal
    sections: list[str]
    pyq_year: int | None
    paper: str | None = None
    subject: str | None = None  # chapter tests: which subject and topic, to group them by area
    topic: str | None = None
    in_progress_attempt: uuid.UUID | None
    attempts: int
    best_score: Decimal | None
    last_attempt: uuid.UUID | None
    locked: bool = False  # paid test the student has no access to (yet)
    unlock_with: list[UnlockOption] = []  # active test series that include it
    demo: DemoInfo | None = None  # its free demo, if it has one


class UnfinishedTest(BaseModel):
    """A test the student started and has not submitted: offered to resume after login and on the exam pages."""
    attempt_id: uuid.UUID
    slug: str
    title: str
    exam_code: str
    exam_name: str
    paused: bool
    seconds_left: int
    answered: int
    question_count: int
    started_at: datetime


class PublicTestCard(BaseModel):
    """A published test as anyone (signed in or not) sees it on the home page."""
    slug: str
    title: str
    exam_code: str
    exam_name: str
    kind: MockTestKind
    is_free: bool
    duration_minutes: int
    question_count: int
    total_marks: Decimal
    pyq_year: int | None
    paper: str | None = None
    pattern: str | None = None  # which paper of the exam's pattern, e.g. "Mains (Paper II) - Workshop Staff (...)"
    subject: str | None  # subject and topic tests
    topic: str | None
    demo: DemoInfo | None = None  # free demo of this test
    unlock_with: list[UnlockOption] = []  # packs that unlock it (paid tests)
    hindi: bool = False  # every question has a Hindi version (Hindi medium)


class MarkingNote(BaseModel):
    section: str
    text: str


class TestInfo(TestCard):
    instructions: str | None
    marking: list[MarkingNote]
    answer_key_release_at: datetime | None
    full_test: DemoInfo | None = None  # set on a demo: the full test, with unlock_with its packs
    # Separately timed tests: (section name, minutes) in the order the sections open.
    section_times: list[tuple[str, int]] | None = None


class HindiText(BaseModel):
    """The Hindi version of a question (Hindi medium). English stays the reference text."""
    stem: str
    options: list[str]
    solution: str | None = None


class PaperOption(BaseModel):
    position: int
    content: str


class PaperQuestion(BaseModel):
    id: int  # mock_test_question id
    number: int
    section_index: int
    type: QuestionType
    stem: str
    options: list[PaperOption]
    nat_unit: str | None
    marks: Decimal
    negative_marks: Decimal
    skip_position: int | None = None  # the paper has a "not attempted" choice after the options, saved at this position
    blank_marks: Decimal = Decimal(0)  # marks lost when nothing is marked
    hi: HindiText | None = None  # never carries the solution while the test runs


class SavedResponse(BaseModel):
    question_id: int
    selected: list[int]
    nat_value: str | None
    marked_for_review: bool
    visited: bool
    time_spent_seconds: int
    seq: int


class Paper(BaseModel):
    attempt_id: uuid.UUID
    test_slug: str
    test_title: str
    exam_name: str
    exam_code: str = ""
    hindi_questions: int = 0  # questions with a Hindi version: the language switch shows when this is > 0
    paused: bool = False  # paused by the student: nothing runs until it is resumed
    paused_at: datetime | None = None  # the time left is deadline_at - paused_at while paused
    pauses_left: int | None = None  # how many more times the student may pause this attempt; None: no limit
    status: AttemptStatus
    server_time: datetime
    started_at: datetime
    deadline_at: datetime
    sections: list[str]
    questions: list[PaperQuestion]
    responses: list[SavedResponse]
    # Separately timed tests: minutes per section, the open section, when its time runs out and the seconds
    # left in every section. Only the open section's questions are sent; the student can switch sections.
    section_minutes: list[int] | None = None
    current_section: int | None = None
    section_deadline_at: datetime | None = None
    section_left_seconds: list[int] | None = None


class AnswerIn(BaseModel):
    question_id: int
    selected: list[int] = Field(default_factory=list, max_length=8)
    nat_value: str | None = Field(default=None, max_length=40)
    marked_for_review: bool = False
    visited: bool = True
    time_spent_seconds: int = Field(default=0, ge=0, le=36000)
    seq: int = Field(ge=0)


class AnswersIn(BaseModel):
    answers: list[AnswerIn] = Field(default_factory=list, max_length=500)


class SwitchSectionIn(AnswersIn):
    to: int = Field(ge=0, le=19)


class SaveOut(BaseModel):
    saved: int
    ignored: int
    status: AttemptStatus
    server_time: datetime
    deadline_at: datetime
    current_section: int | None = None
    section_deadline_at: datetime | None = None
    section_left_seconds: list[int] | None = None


# ---------------- results ----------------

class Breakdown(BaseModel):
    name: str
    questions: int
    correct: int
    incorrect: int
    partial: int
    unanswered: int
    score: Decimal
    max_score: Decimal
    accuracy: float | None  # correct / attempted, %
    time_seconds: int
    level: str | None = None  # strong | average | weak | too_few


class QuestionReview(BaseModel):
    id: int  # mock_test_question id: used to report the question
    number: int
    section: str
    subject: str
    topic: str | None
    type: QuestionType
    stem: str
    options: list[PaperOption]
    correct_positions: list[int]
    nat_answer_min: str | None
    nat_answer_max: str | None
    nat_unit: str | None
    selected: list[int]
    nat_value: str | None
    outcome: str  # correct | incorrect | partial | unanswered
    marks: Decimal
    marks_awarded: Decimal
    time_spent_seconds: int
    marked_for_review: bool
    solution: str | None
    average_time_seconds: int | None
    correct_rate: float | None  # % of ranked students who got it right
    skip_position: int | None = None  # as in PaperQuestion
    bonus: bool = False  # the admin gave this question's marks to everyone
    # easy | medium | hard, and whether measured from students' attempts ("students") or set by the author
    difficulty: str | None = None
    difficulty_source: str | None = None
    # The topper of this test (best first attempt): their outcome, time and answer on this question
    topper_outcome: str | None = None
    topper_time_seconds: int | None = None
    topper_selected: list[int] | None = None
    topper_nat_value: str | None = None
    hi: HindiText | None = None
    option_notes: list[str | None] | None = None  # theory questions: a line on each option, in option order


class Comparison(BaseModel):
    candidates: int
    rank: int | None
    percentile: float | None
    counted_in_ranking: bool
    topper_score: Decimal | None
    average_score: Decimal | None
    average_time_seconds: int | None
    score_distribution: list[dict]


class LeaderRow(BaseModel):
    rank: int
    name: str  # first name and initial only
    score: Decimal
    time_seconds: int | None
    me: bool = False


class PracticeTest(BaseModel):
    slug: str
    title: str
    questions_on_topic: int
    done: bool  # the student has already finished it


class PracticeTopic(BaseModel):
    topic: str
    subject: str
    score_percent: float
    missed: int  # wrong or unanswered in this test
    tests: list[PracticeTest] = []


class HistoryPoint(BaseModel):
    attempt_id: uuid.UUID
    submitted_at: datetime | None
    score: Decimal
    max_score: Decimal
    percentage: float


class Result(BaseModel):
    attempt_id: uuid.UUID
    test_slug: str
    test_title: str
    full_test_slug: str | None = None  # the attempt was a free demo of this test
    exam_name: str
    status: AttemptStatus
    attempt_number: int
    started_at: datetime
    submitted_at: datetime | None
    released: bool
    answer_key_release_at: datetime | None
    score: Decimal | None = None
    max_score: Decimal | None = None
    percentage: float | None = None
    correct: int | None = None
    incorrect: int | None = None
    partial: int | None = None
    unanswered: int | None = None
    accuracy: float | None = None
    time_taken_seconds: int | None = None
    sections: list[Breakdown] = []
    subjects: list[Breakdown] = []
    topics: list[Breakdown] = []
    difficulty: list[Breakdown] = []  # by question difficulty: easy, medium, hard
    topper_is_me: bool = False
    strong_subjects: list[str] = []
    weak_subjects: list[str] = []
    comparison: Comparison | None = None
    leaderboard: list[LeaderRow] = []  # top students of this test (first attempts)
    practice: list[PracticeTopic] = []  # the weakest topics of this attempt, with chapter tests to practise them
    previous_attempts: list[HistoryPoint] = []
    questions: list[QuestionReview] = []


class AttemptHistoryItem(BaseModel):
    attempt_id: uuid.UUID
    test_slug: str
    test_title: str
    exam_code: str
    kind: MockTestKind
    status: AttemptStatus
    attempt_number: int
    started_at: datetime
    submitted_at: datetime | None
    released: bool
    score: Decimal | None
    max_score: Decimal | None
    percentage: float | None
    rank: int | None
    candidates: int | None
    percentile: float | None


class SubjectTrend(BaseModel):
    name: str
    questions: int
    attempted: int
    correct: int
    accuracy: float | None
    level: str


class Performance(BaseModel):
    attempts: list[AttemptHistoryItem]
    subjects: list[SubjectTrend]
    tests_taken: int
    average_percentage: float | None
    best_percentage: float | None


# ---------------- admin: test review ----------------

class ReviewOption(BaseModel):
    position: int
    content: str
    is_correct: bool


class ReviewReport(BaseModel):
    id: int
    reason: str
    comment: str | None
    created_at: datetime


class ReviewQuestion(BaseModel):
    id: int  # mock_test_question id
    number: int | None  # None when dropped
    section_index: int
    section: str
    question_public_id: uuid.UUID
    code: str
    bank_status: str
    bank_version: int
    type: QuestionType
    stem: str
    options: list[ReviewOption]
    nat_answer_min: str | None
    nat_answer_max: str | None
    nat_unit: str | None
    solution: str | None
    subject: str
    topic: str | None
    marks: Decimal
    negative_marks: Decimal
    removal: str | None  # drop | bonus
    removed_note: str | None
    removed_at: datetime | None
    answered: int
    correct: int
    correct_rate: float | None
    open_reports: int
    total_reports: int
    reports: list[ReviewReport]
    bank_differs: bool  # the question bank has a newer version than the copy in this test


class ReviewStats(BaseModel):
    finished_attempts: int
    students: int
    in_progress: int
    average_score: Decimal | None
    highest_score: Decimal | None
    max_score: Decimal
    questions: int
    dropped: int
    bonus: int
    open_reports: int


class AdminTestReview(BaseModel):
    id: int
    slug: str
    title: str
    exam_code: str
    exam_name: str
    kind: MockTestKind
    status: PublishStatus
    is_free: bool
    duration_minutes: int
    release_at: datetime | None
    answer_key_release_at: datetime | None
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime | None
    open_now: bool
    answers_released: bool
    sections: list[str]
    stats: ReviewStats
    questions: list[ReviewQuestion]


class FixOption(BaseModel):
    content: str = Field(max_length=5000)
    is_correct: bool = False


class FixIn(BaseModel):
    """Only what is sent changes."""
    stem: str | None = Field(None, max_length=20000)
    options: list[FixOption] | None = Field(None, max_length=10)
    nat_answer_min: Decimal | None = None
    nat_answer_max: Decimal | None = None
    solution: str | None = Field(None, max_length=20000)
    change_note: str | None = Field(None, max_length=500)
    close_reports: bool = True
    reply: str | None = Field(None, max_length=1000)


class FixOut(BaseModel):
    tests_updated: list[str]
    tests_skipped: list[str]
    attempts_remarked: int
    reports_closed: int
    warnings: list[str]
    question_status: str


class RemoveIn(BaseModel):
    mode: str = Field(pattern="^(drop|bonus|restore)$")
    note: str | None = Field(None, max_length=1000)


class RemoveOut(BaseModel):
    removed: bool  # deleted from a draft test
    attempts_remarked: int
    reports_closed: int
