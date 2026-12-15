"""Rules every question must satisfy, shared by the editor API and the importer."""
import re
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Document, Examination, Question, Subject, Topic
from app.models.enums import QuestionSource, QuestionStatus, QuestionType
from app.schemas.questions import QuestionIn

MIN_OPTIONS = 2
FIRST_PYQ_YEAR = 1980


@dataclass
class Checked:
    """Result of validating a QuestionIn against the catalogue."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    subject: Subject | None = None
    topic: Topic | None = None
    exams: list[Examination] = field(default_factory=list)
    pyq_exam: Examination | None = None
    document: Document | None = None

    @property
    def ok(self) -> bool:
        return not self.errors


def _blank(text: str | None) -> bool:
    return text is None or not text.strip()


def check_structure(q: QuestionIn) -> list[str]:
    """Rules that need no database: stem, options, correct answers, NAT range."""
    errors: list[str] = []
    if _blank(q.stem):
        errors.append("The question text is empty.")

    if q.type in (QuestionType.MCQ, QuestionType.MSQ):
        if len(q.options) < MIN_OPTIONS:
            errors.append(f"{q.type.value} needs at least {MIN_OPTIONS} options.")
        if any(_blank(o.content) for o in q.options):
            errors.append("Every option needs some text.")
        texts = [o.content.strip().lower() for o in q.options if not _blank(o.content)]
        if len(texts) != len(set(texts)):
            errors.append("Two options have the same text.")
        correct = sum(o.is_correct for o in q.options)
        if q.type == QuestionType.MCQ and correct != 1:
            errors.append(f"MCQ must have exactly one correct option (found {correct}).")
        if q.type == QuestionType.MSQ and correct < 1:
            errors.append("MSQ must have at least one correct option.")
        if q.nat_answer_min is not None or q.nat_answer_max is not None:
            errors.append(f"{q.type.value} questions do not take a numerical answer.")
    else:  # NAT
        if q.options:
            errors.append("NAT questions have no options.")
        if q.nat_answer_min is None or q.nat_answer_max is None:
            errors.append("NAT needs the answer range (minimum and maximum; equal for an exact answer).")
        elif q.nat_answer_min > q.nat_answer_max:
            errors.append("NAT answer minimum is larger than the maximum.")

    if q.source == QuestionSource.PREVIOUS_YEAR:
        if not q.pyq_exam_code:
            errors.append("Previous-year questions need the examination they appeared in.")
        if q.pyq_year is None:
            errors.append("Previous-year questions need the year.")
    if q.pyq_year is not None and not FIRST_PYQ_YEAR <= q.pyq_year <= date.today().year:
        errors.append(f"Year must be between {FIRST_PYQ_YEAR} and {date.today().year}.")
    return errors


def check(db: Session, q: QuestionIn, *, exclude_id: int | None = None, index: StemIndex | None = None) -> Checked:
    """Structure plus catalogue look-ups (subject, topic, examinations) and duplicate warning."""
    result = Checked(errors=check_structure(q))

    result.subject = db.get(Subject, q.subject_id)
    if result.subject is None:
        result.errors.append("Unknown subject.")
    if q.topic_id is not None:
        result.topic = db.get(Topic, q.topic_id)
        if result.topic is None or result.topic.subject_id != q.subject_id:
            result.errors.append("The topic does not belong to the chosen subject.")
            result.topic = None

    if q.exam_codes:
        found = {e.code: e for e in db.scalars(select(Examination).where(Examination.code.in_(q.exam_codes)))}
        missing = [c for c in q.exam_codes if c not in found]
        if missing:
            result.errors.append(f"Unknown examination: {', '.join(missing)}.")
        result.exams = [found[c] for c in q.exam_codes if c in found]
    if q.code and exclude_id is None:
        if db.scalars(select(Question.id).where(Question.code == q.code)).first() is not None:
            result.errors.append(f"Question ID {q.code} is already used.")
    if q.source_document_id is not None:
        result.document = db.scalars(select(Document).where(Document.public_id == q.source_document_id)).one_or_none()
        if result.document is None:
            result.errors.append("The source document no longer exists.")
    if q.pyq_exam_code and q.source == QuestionSource.PREVIOUS_YEAR:
        result.pyq_exam = db.scalars(select(Examination).where(Examination.code == q.pyq_exam_code)).one_or_none()
        if result.pyq_exam is None:
            result.errors.append(f"Unknown examination: {q.pyq_exam_code}.")

    if result.subject is not None and not _blank(q.stem):
        twin = (index or StemIndex(db)).find(q.subject_id, q.stem, exclude_id=exclude_id)
        if isinstance(twin, Question):
            result.warnings.append(f"Possible duplicate of question {twin.public_id} ({twin.status.value}).")
        elif twin is not None:
            result.warnings.append(f"Same wording as {twin}.")
    if _blank(q.solution):
        result.warnings.append("No solution yet: students will see only the answer.")
    return result


def publish_problems(question: Question) -> list[str]:
    """Extra rules before a question can be published (it must be usable in a test)."""
    problems = []
    if question.topic_id is None:
        problems.append("Choose a topic before publishing (topic-wise tests need it).")
    if not question.exam_links:
        problems.append("Link at least one examination before publishing.")
    if question.source == QuestionSource.AI_GENERATED and not (question.solution or "").strip():
        problems.append("AI-generated questions need a checked solution before publishing.")
    if question.status != QuestionStatus.IN_REVIEW:
        problems.append("Only questions in review can be published.")
    return problems


_NON_WORD = re.compile(r"[\W_]+", re.UNICODE)


def normalise_stem(stem: str) -> str:
    return _NON_WORD.sub(" ", stem.lower()).strip()


class StemIndex:
    """Normalised question wording per subject, loaded once per subject (fast for big imports)."""

    def __init__(self, db: Session):
        self._db = db
        self._by_subject: dict[int, dict[str, Question | str]] = {}

    def _load(self, subject_id: int) -> dict[str, Question | str]:
        if subject_id not in self._by_subject:
            query = select(Question).where(Question.subject_id == subject_id,
                                           Question.status != QuestionStatus.ARCHIVED)
            self._by_subject[subject_id] = {normalise_stem(q.stem): q for q in self._db.scalars(query)}
        return self._by_subject[subject_id]

    def find(self, subject_id: int, stem: str, *, exclude_id: int | None = None) -> Question | str | None:
        twin = self._load(subject_id).get(normalise_stem(stem))
        if isinstance(twin, Question) and twin.id == exclude_id:
            return None
        return twin

    def add(self, subject_id: int, stem: str, label: str) -> None:
        """Remember a question that is about to be created (e.g. an earlier row of the same file)."""
        self._load(subject_id).setdefault(normalise_stem(stem), label)
