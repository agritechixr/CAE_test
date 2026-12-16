"""Import questions from a CSV, Excel (.xlsx) or JSON file.

One question per row. The whole file is checked first; questions are created
only if every row is valid (all or nothing), always as drafts.
"""
import csv
import io
import json
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Subject, Topic
from app.models.enums import Difficulty, QuestionSource, QuestionType
from app.questions.validation import StemIndex, check
from app.schemas.questions import MAX_OPTIONS, OptionIn, QuestionIn

MAX_ROWS = 2000
MAX_BYTES = 5 * 1024 * 1024
LETTERS = "ABCDEFGH"[:MAX_OPTIONS]
OPTION_COLUMNS = [f"option_{c.lower()}" for c in LETTERS]

COLUMNS = [
    "type", "subject", "topic", "subtopic", "difficulty", "kind", "stem",
    *OPTION_COLUMNS[:6], "correct", "nat_min", "nat_max", "nat_unit", "marks", "solution",
    "exams", "source", "pyq_exam", "pyq_year", "pyq_reference", "question_id",
]
# Extra fields only the JSON format and the document extractor use.
INTERNAL_COLUMNS = ["source_document_id", "source_page"]
REQUIRED_COLUMNS = {"type", "subject", "stem"}

DIFFICULTY_WORDS = {
    "easy": Difficulty.EASY, "e": Difficulty.EASY,
    "moderate": Difficulty.MODERATE, "medium": Difficulty.MODERATE, "m": Difficulty.MODERATE,
    "difficult": Difficulty.DIFFICULT, "hard": Difficulty.DIFFICULT, "d": Difficulty.DIFFICULT,
}

# Theory or numerical (needs a calculation); blank: worked out from the question.
KIND_WORDS = {
    "theory": False, "theoretical": False, "t": False, "conceptual": False,
    "numerical": True, "numeric": True, "n": True, "calculation": True, "calculative": True,
}

TEMPLATE_ROWS = [
    {
        "type": "MCQ", "subject": "FARM_MACHINERY", "topic": "Farm Machinery", "subtopic": "Soil tillage",
        "difficulty": "easy", "kind": "theory", "stem": "Which implement is used for primary tillage?",
        "option_a": "Mould board plough", "option_b": "Seed drill", "option_c": "Sprayer", "option_d": "Thresher",
        "correct": "A", "marks": "1", "solution": "A mould board plough breaks and inverts the soil.",
        "exams": "GATE_AG;ICAR_PG",
    },
    {
        "type": "MSQ", "subject": "SWCE", "topic": "Soil and Water Erosion",
        "difficulty": "moderate", "stem": "Which of the following are mechanical measures of erosion control?",
        "option_a": "Contour bunding", "option_b": "Strip cropping", "option_c": "Bench terracing",
        "option_d": "Mulching", "correct": "A,C", "marks": "2", "exams": "GATE_AG",
    },
    {
        "type": "NAT", "subject": "ENGG_MATH", "topic": "Calculus", "difficulty": "difficult",
        "stem": "Evaluate $\\int_0^1 2x\\,dx$.", "nat_min": "0.99", "nat_max": "1.01", "marks": "2",
        "solution": "$\\int_0^1 2x\\,dx = [x^2]_0^1 = 1$", "exams": "GATE_AG",
        "source": "previous_year", "pyq_exam": "GATE_AG", "pyq_year": "2023", "pyq_reference": "Q.12",
    },
]


def template_csv() -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=COLUMNS)
    writer.writeheader()
    for row in TEMPLATE_ROWS:
        writer.writerow(row)
    return "﻿" + out.getvalue()  # BOM: Excel then opens Hindi text correctly


class ImportFileError(Exception):
    """The file itself cannot be read (wrong format, too big, no header...)."""


def read_rows(file_name: str, data: bytes) -> list[dict[str, str]]:
    if len(data) > MAX_BYTES:
        raise ImportFileError(f"The file is larger than {MAX_BYTES // (1024 * 1024)} MB.")
    name = file_name.lower()
    if name.endswith(".xlsx"):
        rows = _read_xlsx(data)
    elif name.endswith(".csv"):
        rows = _read_csv(data)
    elif name.endswith(".json"):
        rows = json_to_rows(_read_json(data))
    else:
        raise ImportFileError("Upload a .csv, .xlsx or .json file.")
    if len(rows) > MAX_ROWS:
        raise ImportFileError(f"At most {MAX_ROWS} questions per file; split it into smaller files.")
    return rows


def _normalise_header(names: list[str]) -> list[str]:
    header = [re.sub(r"\s+", "_", (n or "").strip().lower()) for n in names]
    missing = REQUIRED_COLUMNS - set(header)
    if missing:
        raise ImportFileError(f"Missing column(s): {', '.join(sorted(missing))}. Download the template.")
    return header


def _read_csv(data: bytes) -> list[dict[str, str]]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ImportFileError("Save the CSV as UTF-8 (Excel: Save As → CSV UTF-8).") from exc
    reader = csv.reader(io.StringIO(text))
    try:
        header = _normalise_header(next(reader))
    except StopIteration as exc:
        raise ImportFileError("The file is empty.") from exc
    return [dict(zip(header, row, strict=False)) for row in reader]


def _read_json(data: bytes) -> list[dict]:
    try:
        parsed = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ImportFileError(f"Not valid JSON: {exc}.") from exc
    items = parsed.get("questions") if isinstance(parsed, dict) else parsed
    if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
        raise ImportFileError('JSON must be a list of questions, or {"questions": [...]}.')
    return items


SOURCE_WORDS = {
    "pyq": "previous_year", "previous_year": "previous_year", "previous year": "previous_year",
    "original": "original", "own": "original", "notes": "original",
    "ai": "ai_generated", "ai_generated": "ai_generated", "ai-generated": "ai_generated", "generated": "ai_generated",
}


def json_to_rows(items: list[dict]) -> list[dict[str, str]]:
    """Questions in the JSON exchange format -> the same rows a spreadsheet gives.

    {"exam": "ICAR_PG" or ["ICAR_PG", ...], "subject": "...", "topic": "...", "subtopic": "...",
     "type": "MCQ", "question": "...", "options": [{"key": "A", "text": "..."}, ...],
     "correct_answer": ["B"], "numerical_answer": {"min": 2.45, "max": 2.55, "unit": "kW"},
     "explanation": "...", "difficulty": "Easy", "kind": "theory" | "numerical" (optional), "marks": 1, "question_id": "AG-SWC-0001",
     "source": {"type": "PYQ" | "original" | "AI", "exam": "ICAR_PG", "year": 2024, "reference": "Q.12",
                "document_id": "<uuid>", "page": 3}}
    "status" is ignored: imported questions always start as drafts.
    """
    def text(value) -> str:
        return "" if value is None else str(value)

    rows = []
    for item in items:
        exams = item.get("exams", item.get("exam", []))
        exams = [exams] if isinstance(exams, str) else list(exams or [])
        source = item.get("source") or {}
        if isinstance(source, str):
            source = {"type": source}
        correct = item.get("correct_answer", [])
        correct = [correct] if isinstance(correct, str) else list(correct or [])
        nat = item.get("numerical_answer") or {}
        if not isinstance(nat, dict):
            nat = {"min": nat, "max": nat}
        row = {
            "type": text(item.get("type")), "subject": text(item.get("subject")), "topic": text(item.get("topic")),
            "subtopic": text(item.get("subtopic")), "difficulty": text(item.get("difficulty")),
            "kind": text(item.get("kind")),
            "stem": text(item.get("question", item.get("stem"))), "correct": ",".join(map(str, correct)),
            "nat_min": text(nat.get("min")), "nat_max": text(nat.get("max")), "nat_unit": text(nat.get("unit")),
            "marks": text(item.get("marks")), "solution": text(item.get("explanation", item.get("solution"))),
            "exams": ";".join(exams), "question_id": text(item.get("question_id")),
            "source": SOURCE_WORDS.get(text(source.get("type")).strip().lower(), text(source.get("type"))),
            "pyq_exam": text(source.get("exam") or (exams[0] if source.get("year") and exams else "")),
            "pyq_year": text(source.get("year")), "pyq_reference": text(source.get("reference")),
            "source_document_id": text(source.get("document_id")), "source_page": text(source.get("page")),
        }
        options = item.get("options") or []
        keyed = {text(o.get("key")).strip().upper(): text(o.get("text")) for o in options if isinstance(o, dict)}
        if keyed and all(k in LETTERS for k in keyed):
            for k, v in keyed.items():
                row[f"option_{k.lower()}"] = v
        else:  # plain list of option texts
            for i, o in enumerate(options[:MAX_OPTIONS]):
                row[OPTION_COLUMNS[i]] = text(o.get("text") if isinstance(o, dict) else o)
        rows.append(row)
    return rows


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _read_xlsx(data: bytes) -> list[dict[str, str]]:
    from openpyxl import load_workbook

    try:
        workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl raises many types for damaged files
        raise ImportFileError("Could not read the Excel file. Save it as .xlsx and try again.") from exc
    try:
        rows = workbook.worksheets[0].iter_rows(values_only=True)
        try:
            header = _normalise_header([_cell(v) for v in next(rows)])
        except StopIteration as exc:
            raise ImportFileError("The first sheet is empty.") from exc
        return [dict(zip(header, (_cell(v) for v in row), strict=False)) for row in rows]
    finally:
        workbook.close()


@dataclass
class Catalogue:
    """Subjects and topics looked up by code or name, case-insensitively."""

    subjects: dict[str, Subject] = field(default_factory=dict)
    topics: dict[tuple[int, int | None, str], Topic] = field(default_factory=dict)

    @classmethod
    def load(cls, db: Session) -> "Catalogue":
        cat = cls()
        for s in db.scalars(select(Subject)):
            cat.subjects[s.code.lower()] = s
            cat.subjects.setdefault(s.name.strip().lower(), s)
        for t in db.scalars(select(Topic).options(selectinload(Topic.subtopics))):
            for key in (t.code.lower(), t.name.strip().lower()):
                cat.topics.setdefault((t.subject_id, t.parent_id, key), t)
        return cat

    def topic(self, subject_id: int, parent_id: int | None, text: str) -> Topic | None:
        return self.topics.get((subject_id, parent_id, text.strip().lower()))


def _decimal(text: str, label: str, errors: list[str]) -> Decimal | None:
    if not text.strip():
        return None
    try:
        return Decimal(text.strip().replace(",", ""))
    except InvalidOperation:
        errors.append(f"{label} is not a number: {text!r}.")
        return None


def parse_row(row: dict[str, str], cat: Catalogue) -> tuple[QuestionIn | None, list[str]]:
    """Turn one file row into a QuestionIn, or explain what is wrong with it."""
    get = lambda name: (row.get(name) or "").strip()  # noqa: E731
    errors: list[str] = []

    qtype = get("type").upper()
    if qtype not in QuestionType.__members__:
        errors.append("type must be MCQ, MSQ or NAT.")

    subject = cat.subjects.get(get("subject").lower())
    if subject is None:
        errors.append(f"Unknown subject {get('subject')!r} (use its code, e.g. FARM_MACHINERY, or exact name).")
    topic = None
    if subject is not None and get("topic"):
        topic = cat.topic(subject.id, None, get("topic"))
        if topic is None:
            errors.append(f"Topic {get('topic')!r} is not in {subject.name}.")
        elif get("subtopic"):
            sub = cat.topic(subject.id, topic.id, get("subtopic"))
            if sub is None:
                errors.append(f"Subtopic {get('subtopic')!r} is not under {topic.name}.")
            topic = sub or topic
    elif get("subtopic"):
        errors.append("A subtopic needs its topic.")

    difficulty = Difficulty.MODERATE
    if get("difficulty"):
        difficulty = DIFFICULTY_WORDS.get(get("difficulty").lower())
        if difficulty is None:
            errors.append("difficulty must be easy, moderate or difficult.")

    is_numerical = None
    if get("kind"):
        is_numerical = KIND_WORDS.get(get("kind").lower())
        if is_numerical is None:
            errors.append("kind must be theory or numerical (or blank to detect it).")

    options = [get(c) for c in OPTION_COLUMNS]
    while options and not options[-1]:
        options.pop()
    correct = {c for c in re.sub(r"[\s,;/&]+", "", get("correct").upper())}
    bad_letters = correct - set(LETTERS[:len(options)])
    if bad_letters and qtype in ("MCQ", "MSQ"):
        errors.append(f"correct refers to option(s) {', '.join(sorted(bad_letters))} that are empty.")

    nat_min = _decimal(get("nat_min"), "nat_min", errors)
    nat_max = _decimal(get("nat_max"), "nat_max", errors)
    if qtype == "NAT":
        nat_min, nat_max = nat_min if nat_min is not None else nat_max, nat_max if nat_max is not None else nat_min
    marks = _decimal(get("marks"), "marks", errors) or Decimal("1")

    source = QuestionSource.ORIGINAL
    if get("source"):
        word = SOURCE_WORDS.get(get("source").lower(), get("source").lower().replace(" ", "_").replace("-", "_"))
        try:
            source = QuestionSource(word)
        except ValueError:
            errors.append("source must be original, previous_year (PYQ) or ai_generated (AI).")
    elif get("pyq_exam") or get("pyq_year"):
        source = QuestionSource.PREVIOUS_YEAR
    pyq_year = None
    if get("pyq_year"):
        if get("pyq_year").isdigit():
            pyq_year = int(get("pyq_year"))
        else:
            errors.append("pyq_year must be a year such as 2023.")

    if errors:
        return None, errors
    try:
        q = QuestionIn(
            type=QuestionType(qtype), stem=get("stem"),
            options=[OptionIn(content=text, is_correct=LETTERS[i] in correct) for i, text in enumerate(options)]
            if qtype != "NAT" else [],
            nat_answer_min=nat_min, nat_answer_max=nat_max, nat_unit=get("nat_unit") or None,
            solution=get("solution") or None, difficulty=difficulty, default_marks=marks, is_numerical=is_numerical,
            subject_id=subject.id, topic_id=topic.id if topic else None,
            exam_codes=[c for c in re.split(r"[;,]", get("exams")) if c.strip()],
            source=source, pyq_exam_code=get("pyq_exam") or None, pyq_year=pyq_year,
            pyq_reference=get("pyq_reference") or None,
            code=get("question_id") or None,
            source_document_id=get("source_document_id") or None,
            source_page=int(get("source_page")) if get("source_page").isdigit() else None,
        )
    except ValidationError as exc:
        return None, [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
    return q, []


@dataclass
class RowResult:
    row: int  # spreadsheet row number (header is row 1)
    question: QuestionIn | None
    errors: list[str]
    warnings: list[str]


def check_file(db: Session, rows: list[dict[str, str]], *, first: int = 2,
               label: str = "row") -> tuple[list[RowResult], StemIndex]:
    """Validate every row. Spreadsheet row numbers start at 2 (the header is row 1); JSON items at 1."""
    cat = Catalogue.load(db)
    index = StemIndex(db)
    codes_seen: dict[str, int] = {}
    results = []
    for number, row in enumerate(rows, start=first):
        if not any((v or "").strip() for v in row.values()):
            continue  # blank line
        question, errors = parse_row(row, cat)
        warnings: list[str] = []
        if question is not None:
            checked = check(db, question, index=index)
            errors, warnings = list(checked.errors), checked.warnings
            if question.code:
                if question.code in codes_seen:
                    errors.append(f"Question ID {question.code} is also used in {label} {codes_seen[question.code]}.")
                codes_seen.setdefault(question.code, number)
            if not errors:
                index.add(question.subject_id, question.stem, f"{label} {number} of this file")
        results.append(RowResult(number, question, errors, warnings))
    return results, index
