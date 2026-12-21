"""Admin side of mock tests: build (by hand or from the question bank), check and publish.

Publishing freezes a snapshot of every question in the test, so the paper and its
answer key cannot change after students have taken it.
"""
import random
import re
import uuid
from collections import defaultdict
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.models import (
    Attempt, Examination, ExaminationSubject, ExamPattern, MarkingScheme, MockTest, MockTestQuestion,
    MockTestSection, Question, QuestionExamination, Subject, TestSeries, TestSeriesItem, Topic,
)
from app.mocktests import demo, difficulty
from app.mocktests.syllabus import Syllabus, Target
from app.models.enums import MockTestKind, PublishStatus, QuestionSource, QuestionStatus
from app.schemas.mocktests import (
    AdminSection, AdminTest, AdminTestQuestion, AdminTestSummary, GenerateIn, SectionsIn, TestDetailsIn,
)

KIND_LABEL = {
    MockTestKind.FULL_LENGTH: "Full-length mock test",
    MockTestKind.SUBJECT_WISE: "Subject test",
    MockTestKind.TOPIC_WISE: "Topic test",
    MockTestKind.PREVIOUS_YEAR: "Previous-year paper",
}


def bad(message: str, status: int = 422) -> HTTPException:
    return HTTPException(status, detail=message)


# ---------------- lookups ----------------

def exam_by_code(db: Session, code: str) -> Examination:
    exam = db.scalar(select(Examination).where(Examination.code == code))
    if exam is None:
        raise bad(f"Unknown exam code {code!r}.")
    return exam


def pattern_for(db: Session, exam: Examination, pattern_id: int | None) -> ExamPattern | None:
    if pattern_id is not None:
        pattern = db.get(ExamPattern, pattern_id)
        if pattern is None or pattern.examination_id != exam.id:
            raise bad("That paper pattern does not belong to this exam.")
        return pattern
    return db.scalar(select(ExamPattern).where(ExamPattern.examination_id == exam.id, ExamPattern.is_active)
                     .order_by(ExamPattern.effective_from_year.desc(), ExamPattern.display_order))


def scheme_by_code(db: Session, code: str) -> MarkingScheme:
    scheme = db.scalar(select(MarkingScheme).where(MarkingScheme.code == code))
    if scheme is None:
        raise bad(f"Unknown marking scheme {code!r}.")
    return scheme


def default_scheme(db: Session, pattern: ExamPattern | None) -> MarkingScheme:
    if pattern is not None:
        return db.get(MarkingScheme, pattern.marking_scheme_id)
    return scheme_by_code(db, "NO_NEGATIVE")


def get_test(db: Session, test_id: int) -> MockTest:
    test = db.scalar(select(MockTest).where(MockTest.id == test_id).options(
        selectinload(MockTest.sections).selectinload(MockTestSection.questions)))
    if test is None:
        raise bad("Test not found.", 404)
    return test


def attempt_count(db: Session, test: MockTest) -> int:
    return db.scalar(select(func.count()).select_from(Attempt).where(Attempt.mock_test_id == test.id)) or 0


def _slug(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:120] or "test"
    return f"{base}-{uuid.uuid4().hex[:6]}"


def _topic_ids(db: Session, topic_id: int) -> list[int]:
    return [topic_id, *db.scalars(select(Topic.id).where(Topic.parent_id == topic_id))]


# ---------------- details ----------------

def _apply_details(db: Session, test: MockTest, data: TestDetailsIn, exam: Examination) -> None:
    pattern = pattern_for(db, exam, data.pattern_id) if data.pattern_id else None
    subject = None
    if data.subject_code:
        subject = db.scalar(select(Subject).where(Subject.code == data.subject_code))
        if subject is None:
            raise bad(f"Unknown subject code {data.subject_code!r}.")
    topic = db.get(Topic, data.topic_id) if data.topic_id else None
    if data.topic_id and topic is None:
        raise bad("Unknown topic.")
    if topic is not None:
        if subject is None:
            subject = db.get(Subject, topic.subject_id)
        elif topic.subject_id != subject.id:
            raise bad("The topic is not in that subject.")
    if data.kind == MockTestKind.SUBJECT_WISE and subject is None:
        raise bad("A subject test needs a subject.")
    if data.kind == MockTestKind.TOPIC_WISE and topic is None:
        raise bad("A topic test needs a topic.")
    if data.kind == MockTestKind.PREVIOUS_YEAR and not data.pyq_year:
        raise bad("A previous-year paper needs the year.")
    _check_release(data.release_at, data.answer_key_release_at)

    test.title = data.title.strip()
    test.examination_id = exam.id
    test.kind = data.kind
    test.exam_pattern_id = pattern.id if pattern else None
    test.subject_id = subject.id if subject else None
    test.topic_id = topic.id if topic else None
    test.pyq_year = data.pyq_year
    test.paper = (data.paper or "").strip() or None
    test.duration_minutes = data.duration_minutes
    test.instructions = (data.instructions or "").strip() or None
    test.is_free = data.is_free
    test.release_at = data.release_at
    test.answer_key_release_at = data.answer_key_release_at


def _check_release(release_at, key_at) -> None:
    if release_at and key_at and clock.aware(key_at) < clock.aware(release_at):
        raise bad("Answers cannot be released before the test opens.")


def create(db: Session, data: TestDetailsIn, user_id: str) -> MockTest:
    exam = exam_by_code(db, data.exam_code)
    test = MockTest(slug=_slug(data.title), created_by_id=uuid.UUID(user_id), status=PublishStatus.DRAFT)
    _apply_details(db, test, data, exam)
    pattern = pattern_for(db, exam, data.pattern_id)
    test.sections.append(MockTestSection(position=0, name=exam.short_name,
                                         marking_scheme_id=default_scheme(db, pattern).id))
    db.add(test)
    db.flush()
    return test


def update_details(db: Session, test: MockTest, data: TestDetailsIn) -> None:
    if test.status == PublishStatus.DRAFT:
        _apply_details(db, test, data, exam_by_code(db, data.exam_code))
        return
    # Published or archived: the paper is fixed; only what students see around it can change.
    exam = db.get(Examination, test.examination_id)
    if data.exam_code != exam.code or data.duration_minutes != test.duration_minutes or data.kind != test.kind:
        raise bad("This test is published: its exam, type and duration are fixed. Unpublish it first "
                  "(possible only before anyone has taken it).", 409)
    _check_release(data.release_at, data.answer_key_release_at)
    test.title = data.title.strip()
    test.instructions = (data.instructions or "").strip() or None
    test.is_free = data.is_free
    test.release_at = data.release_at
    test.answer_key_release_at = data.answer_key_release_at


# ---------------- sections and questions ----------------

def set_sections(db: Session, test: MockTest, data: SectionsIn) -> list[str]:
    if test.status != PublishStatus.DRAFT:
        raise bad("Only draft tests can be changed. Unpublish it first.", 409)
    ids = [q.question_id for s in data.sections for q in s.questions]
    if len(ids) != len(set(ids)):
        raise bad("A question appears twice in this test.")
    found = {q.public_id: q for q in db.scalars(select(Question).where(Question.public_id.in_(ids)))} if ids else {}
    missing = [str(i) for i in ids if i not in found]
    if missing:
        raise bad(f"Unknown question(s): {', '.join(missing[:5])}.")
    schemes = {s.marking_scheme_code: scheme_by_code(db, s.marking_scheme_code) for s in data.sections}

    before = [s.duration_minutes for s in test.sections]
    test.sections.clear()
    db.flush()
    for pos, s in enumerate(data.sections):
        minutes = s.duration_minutes if "duration_minutes" in s.model_fields_set else (
            before[pos] if pos < len(before) else None)
        section = MockTestSection(position=pos, name=s.name.strip(), marking_scheme_id=schemes[s.marking_scheme_code].id,
                                  duration_minutes=minutes)
        test.sections.append(section)
        for qpos, item in enumerate(s.questions):
            section.questions.append(MockTestQuestion(
                mock_test_id=test.id, question_id=found[item.question_id].id, position=qpos,
                marks=item.marks, negative_marks_override=item.negative_marks_override))
    db.flush()
    return [f"{found[i].code} is not published yet: publish it before publishing the test."
            for i in ids if found[i].status != QuestionStatus.PUBLISHED]


class Picker:
    """Chooses the questions for a generated test.

    With `whole_bank`, any published question fits if its topic matches the target's syllabus
    (see app/mocktests/syllabus.py), whichever exam it came from. Without it, only questions
    tagged for the exam are used, filtered by subject or topic as before.
    """

    def __init__(self, db: Session, exam: Examination, data: GenerateIn, pattern: ExamPattern | None):
        self.db, self.exam, self.whole_bank = db, exam, data.whole_bank
        types = data.question_types
        if types is None and data.whole_bank and pattern is not None:
            types = (pattern.blueprint or {}).get("question_types")
        self.types = [str(getattr(t, "value", t)) for t in types] if types else None
        self.avoid: set[int] = set()
        if data.avoid_series_id is not None:
            if self.db.get(TestSeries, data.avoid_series_id) is None:
                raise bad("Unknown test series.")
            self.avoid = set(db.scalars(
                select(MockTestQuestion.question_id).join(TestSeriesItem,
                                                          TestSeriesItem.mock_test_id == MockTestQuestion.mock_test_id)
                .where(TestSeriesItem.series_id == data.avoid_series_id)))
        self.tagged = set(db.scalars(select(QuestionExamination.question_id)
                                     .where(QuestionExamination.examination_id == exam.id)))
        self.syllabus = Syllabus(db) if data.whole_bank else None
        self._bank: list[Question] | None = None
        self._levels: dict[int, str] | None = None
        self.from_other_exams = 0

    def _published(self) -> list[Question]:
        if self._bank is None:
            query = select(Question).where(Question.status == QuestionStatus.PUBLISHED)
            if self.types:
                query = query.where(Question.type.in_(self.types))
            if not self.whole_bank:
                query = query.where(Question.id.in_(self.tagged)) if self.tagged else query.where(False)
            self._bank = [q for q in self.db.scalars(query.order_by(Question.id)) if q.id not in self.avoid]
        return self._bank

    def pool(self, *, subject_ids: list[int] | None = None, topic_id: int | None = None
             ) -> list[tuple[Question, int]]:
        """Questions that fit, each with the group to spread picks over."""
        bank = self._published()
        if not self.whole_bank:
            if topic_id is not None:
                ids = set(_topic_ids(self.db, topic_id))
                return [(q, q.topic_id) for q in bank if q.topic_id in ids]
            return [(q, q.subject_id) for q in bank if subject_ids is None or q.subject_id in subject_ids]
        if topic_id is not None:
            target: Target = self.syllabus.target([topic_id])
        else:
            if subject_ids is None:
                subject_ids = list(self.db.scalars(select(ExaminationSubject.subject_id)
                                                   .where(ExaminationSubject.examination_id == self.exam.id)))
            target = self.syllabus.subject_target(subject_ids)
        out = []
        for q in bank:
            g = target.group(q.topic_id, q.subject_id)
            if g is None:
                continue
            if topic_id is not None:
                g = q.topic_id or 0
            elif subject_ids is not None and len(subject_ids) > 1:
                g = self.syllabus.subject_of.get(g, -g)  # several subjects: spread over subjects
            out.append((q, g))
        return out

    def level(self, q: Question) -> str:
        """easy | medium | hard: measured from students' attempts, else the author's difficulty."""
        if self._levels is None:
            self._levels = {qid: lv for qid, (lv, _) in difficulty.effective_levels(self.db).items()}
        return self._levels.get(q.id, "medium")

    def note(self, chosen: list[Question]) -> None:
        self.from_other_exams += sum(1 for q in chosen if q.id not in self.tagged)


def _spread(pool: list[tuple[Question, int]], count: int, rng: random.Random) -> list[Question]:
    """Pick `count` questions, taking the groups (subjects or topics) in turn so every one is covered."""
    groups: dict[int, list[Question]] = defaultdict(list)
    for q, g in pool:
        groups[g].append(q)
    for g in groups.values():
        rng.shuffle(g)
    order = list(groups)
    rng.shuffle(order)
    picked: list[Question] = []
    while len(picked) < count and any(groups.values()):
        for sid in order:
            if groups[sid] and len(picked) < count:
                picked.append(groups[sid].pop())
    return picked


def _mix(pool: list[tuple[Question, int]], count: int, rng: random.Random, percent: int | None,
         label: str, warnings: list[str]) -> list[Question]:
    """Pick `count` questions with `percent`% numerical and the rest theory (any mix when percent is None).

    If one kind runs short, the other fills the gap and a warning gives the actual mix.
    """
    if percent is None:
        return _spread(pool, count, rng)
    numerical = [(q, g) for q, g in pool if q.is_numerical]
    theory = [(q, g) for q, g in pool if not q.is_numerical]
    target = round(count * percent / 100)
    picked_num = _spread(numerical, target, rng)
    picked_theory = _spread(theory, count - len(picked_num), rng)
    short = count - len(picked_num) - len(picked_theory)
    if short > 0:  # not enough theory: take more numerical questions
        taken = {q.id for q in picked_num}
        picked_num += _spread([(q, g) for q, g in numerical if q.id not in taken], short, rng)
    chosen = picked_num + picked_theory
    if chosen and len(picked_num) != target:
        warnings.append(f"{label}: {len(picked_num)} numerical and {len(picked_theory)} theory questions "
                        f"({round(100 * len(picked_num) / len(chosen))}% numerical); the target was {percent}%.")
    rng.shuffle(chosen)
    return chosen


def _difficulty_mix(data: GenerateIn, pattern: ExamPattern | None) -> dict[str, int] | None:
    """The easy/medium/hard share asked for, else the pattern's (blueprint "difficulty_mix"), else None (any mix)."""
    if data.difficulty_mix:
        return data.difficulty_mix
    mix = ((pattern.blueprint or {}) if pattern else {}).get("difficulty_mix")
    return {k: int(v) for k, v in mix.items()} if mix else None


def _pick(picker: "Picker", pool: list[tuple[Question, int]], count: int, rng: random.Random, percent: int | None,
          label: str, warnings: list[str], mix: dict[str, int] | None) -> list[Question]:
    """Like _mix, and with a difficulty mix: each level gets its share of the count (theory/numerical share kept
    inside each level). A level that runs short is filled from the others, with a warning."""
    if not mix or count <= 0:
        return _mix(pool, count, rng, percent, label, warnings)
    targets = {lv: count * mix.get(lv, 0) // 100 for lv in difficulty.LEVELS}
    for lv in sorted(difficulty.LEVELS, key=lambda lv: -(count * mix.get(lv, 0) % 100)):  # largest remainders
        if sum(targets.values()) >= count:
            break
        if mix.get(lv):
            targets[lv] += 1
    chosen: list[Question] = []
    short: list[str] = []
    quiet: list[str] = []  # per-level numerical-mix notes would repeat
    for lv in difficulty.LEVELS:
        if not targets[lv]:
            continue
        got = _mix([(q, g) for q, g in pool if picker.level(q) == lv], targets[lv], rng, percent, label, quiet)
        chosen += got
        if len(got) < targets[lv]:
            short.append(f"{lv} {len(got)} of {targets[lv]}")
    if len(chosen) < count:
        taken = {q.id for q in chosen}
        chosen += _mix([(q, g) for q, g in pool if q.id not in taken], count - len(chosen), rng, percent, label, quiet)
    if short:
        warnings.append(f"{label}: not enough questions at some levels ({', '.join(short)}); filled from the others.")
    rng.shuffle(chosen)
    return chosen


def _numerical_percent(data: GenerateIn, pattern: ExamPattern | None, part: dict | None = None,
                       subject_code: str | None = None) -> int | None:
    """The share asked for, else the pattern's: the section's own (for a subject or topic test, the
    section that holds its subject), else the whole paper's."""
    if data.numerical_percent is not None:
        return data.numerical_percent
    if not data.use_pattern_mix or pattern is None:
        return None
    blueprint = pattern.blueprint or {}
    if part is None and subject_code:
        part = next((s for s in blueprint.get("sections") or [] if subject_code in (s.get("subject_codes") or [])),
                    None)
    value = (part or {}).get("numerical_percent", blueprint.get("numerical_percent"))
    return int(value) if value is not None else None


def _weights(db: Session, exam: Examination, data: GenerateIn) -> dict[str, float]:
    """Subject code -> percent of the paper's marks: given in the request, else the exam's subject weightage."""
    if not data.use_weightage:
        return {}
    if data.weightage is not None:
        return {code.strip().upper(): float(w) for code, w in data.weightage.items() if w and float(w) > 0}
    rows = db.execute(select(Subject.code, ExaminationSubject.weightage_percent)
                      .join(ExaminationSubject, ExaminationSubject.subject_id == Subject.id)
                      .where(ExaminationSubject.examination_id == exam.id,
                             ExaminationSubject.weightage_percent.is_not(None))).all()
    return {code: float(w) for code, w in rows if w and float(w) > 0}


def _quotas(part: dict, codes: list[str], weights: dict[str, float], pattern: ExamPattern) -> dict[str, int] | None:
    """How many of a section's questions each weighted subject gets; None when no subject of it has a weight.

    A subject's weight is its percent of the whole paper's marks, so its share of the section is
    weight x paper marks / section marks (by question count when marks are not known). When every
    subject of the section is weighted the shares are scaled to fill it exactly; otherwise the
    unweighted subjects share what is left.
    """
    want = int(part.get("questions") or 0)
    weighted = {c: weights[c] for c in codes if c in weights}
    if not weighted or want <= 0 or len(codes) < 2:
        return None
    paper_marks = float(pattern.total_marks or 0)
    section_marks = float(part.get("marks") or 0)
    if paper_marks and section_marks:
        share = {c: w / 100 * paper_marks / section_marks for c, w in weighted.items()}
    else:
        share = {c: w / 100 * float(pattern.total_questions or want) / want for c, w in weighted.items()}
    total = sum(share.values())
    if len(weighted) == len(codes) or total > 1:
        share = {c: v / total for c, v in share.items()}  # fill the section exactly
    raw = {c: want * v for c, v in share.items()}
    quotas = {c: int(v) for c, v in raw.items()}
    target = round(sum(raw.values()))
    for c in sorted(raw, key=lambda c: raw[c] - quotas[c], reverse=True)[:max(0, target - sum(quotas.values()))]:
        quotas[c] += 1  # largest remainders
    return quotas


def _marks(q: Question, pattern: ExamPattern | None) -> Decimal:
    values = (pattern.blueprint or {}).get("mark_values") if pattern else None
    if values and len(values) == 1:
        return Decimal(str(values[0]))
    return q.default_marks


def _n(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _reference_number(q: Question) -> tuple[int, str]:
    numbers = re.findall(r"\d+", q.pyq_reference or "")
    return (int(numbers[-1]) if numbers else 10**6, q.code)


def _paper_questions(pool: list[Question], paper: str | None) -> list[Question]:
    """One paper's questions from an exam-year's previous-year questions.

    Some exams set several papers a year (ICAR AIEEA PG: one per subject; BPSC: Paper I and II). Their
    questions carry the paper in the reference ("ICAR PG Agronomy 2022, Q.5"; "Paper I, Q.5"). Named paper:
    the questions whose reference names it. No paper: questions whose reference names no paper (the
    exam's own, e.g. ICAR PG Agricultural Engineering) if there are any, else all (BPSC's two papers together).
    """
    if paper and paper.strip():
        named = re.compile(rf"\b{re.escape(paper.strip())}\b", re.IGNORECASE)  # "Paper I" is not "Paper II"
        return [q for q in pool if named.search(q.pyq_reference or "")]
    plain = [q for q in pool if ", Q." not in (q.pyq_reference or "")]
    return plain or pool


def generate(db: Session, data: GenerateIn, user_id: str) -> tuple[MockTest, list[str]]:
    exam = exam_by_code(db, data.exam_code)
    pattern = pattern_for(db, exam, data.pattern_id)
    scheme = default_scheme(db, pattern)
    rng = random.Random(data.seed)
    warnings: list[str] = []
    sections: list[tuple[str, list[Question]]] = []
    subject = topic = None
    picker = Picker(db, exam, data, pattern)
    levels_mix = _difficulty_mix(data, pattern)
    available = "published and matching this exam's syllabus" if data.whole_bank else \
        "published and tagged for this exam"

    if data.kind == MockTestKind.FULL_LENGTH:
        if pattern is None:
            raise bad("This exam has no paper pattern yet: add one, or build the test by hand.")
        blueprint = pattern.blueprint or {}
        plan = blueprint.get("sections") or [{
            "name": exam.short_name, "questions": pattern.total_questions or 0,
            "subject_codes": blueprint.get("subject_codes") or [],
        }]
        used: set[int] = set()
        weights = _weights(db, exam, data)
        for part in plan:
            codes = part.get("subject_codes") or []
            subject_ids = list(db.scalars(select(Subject.id).where(Subject.code.in_(codes)))) if codes else None
            want = int(part.get("questions") or 0)
            percent = _numerical_percent(data, pattern, part)
            quotas = _quotas(part, codes, weights, pattern) if codes else None
            chosen = []
            if quotas:
                ids = dict(db.execute(select(Subject.code, Subject.id).where(Subject.code.in_(list(quotas)))).all())
                names = dict(db.execute(select(Subject.code, Subject.name).where(Subject.code.in_(list(quotas)))).all())
                for code, n in quotas.items():
                    if code not in ids or n <= 0:
                        continue
                    pool = [(q, g) for q, g in picker.pool(subject_ids=[ids[code]]) if q.id not in used]
                    got = _pick(picker, pool, n, rng, percent, f"{part['name']}, {names[code]}", warnings, levels_mix)
                    used.update(q.id for q in got)
                    chosen += got
                    if len(got) < n:
                        warnings.append(f"{part['name']}: {names[code]} has {len(got)} of its {n} questions "
                                        f"(weightage); the rest come from the section's other subjects.")
            if quotas and len(chosen) < want:  # the section's unweighted subjects share what is left
                rest_ids = list(db.scalars(select(Subject.id).where(Subject.code.in_(
                    [c for c in codes if c not in quotas]))))
                if rest_ids:
                    pool = [(q, g) for q, g in picker.pool(subject_ids=rest_ids) if q.id not in used]
                    got = _pick(picker, pool, want - len(chosen), rng, percent, part["name"], warnings, levels_mix)
                    used.update(q.id for q in got)
                    chosen += got
            if len(chosen) < want:  # no weightage, or not enough questions: any subject of the section
                pool = [(q, g) for q, g in picker.pool(subject_ids=subject_ids) if q.id not in used]
                chosen += _pick(picker, pool, want - len(chosen), rng, percent, part["name"], warnings, levels_mix)
            if quotas:
                rng.shuffle(chosen)  # subjects mixed through the section, as in the paper
            used.update(q.id for q in chosen)
            picker.note(chosen)
            if len(chosen) < want:
                warnings.append(f"{part['name']}: only {len(chosen)} of {want} questions are available "
                                f"({available}).")
            sections.append((part["name"], chosen))
        duration = data.duration_minutes or pattern.duration_minutes
        default_title = f"{exam.short_name} full-length mock test"
    elif data.kind in (MockTestKind.SUBJECT_WISE, MockTestKind.TOPIC_WISE):
        if data.kind == MockTestKind.TOPIC_WISE:
            topic = db.get(Topic, data.topic_id) if data.topic_id else None
            if topic is None:
                raise bad("Choose the topic.")
            subject = db.get(Subject, topic.subject_id)
            pool = picker.pool(topic_id=topic.id)
            name = topic.name
        else:
            subject = db.scalar(select(Subject).where(Subject.code == (data.subject_code or "")))
            if subject is None:
                raise bad("Choose the subject.")
            pool = picker.pool(subject_ids=[subject.id])
            name = subject.name
        want = data.question_count or 20
        chosen = _pick(picker, pool, want, rng, _numerical_percent(data, pattern, subject_code=subject.code), name, warnings, levels_mix)
        picker.note(chosen)
        if len(chosen) < want:
            warnings.append(f"Only {len(chosen)} of {want} questions are available for {name}.")
        sections.append((name, chosen))
        per_question = (pattern.duration_minutes / pattern.total_questions) if pattern and pattern.total_questions else 2
        duration = data.duration_minutes or max(5, round(per_question * max(len(chosen), 1)))
        default_title = f"{exam.short_name}: {name}"
    else:  # previous year
        if not data.pyq_year:
            raise bad("Choose the year of the paper.")
        pool = _paper_questions(list(db.scalars(select(Question).where(
            Question.status == QuestionStatus.PUBLISHED, Question.source == QuestionSource.PREVIOUS_YEAR,
            Question.pyq_examination_id == exam.id, Question.pyq_year == data.pyq_year))), data.paper)
        chosen = sorted(pool, key=_reference_number)
        if pattern and pattern.total_questions and len(chosen) < pattern.total_questions:
            warnings.append(f"{len(chosen)} published questions from {exam.short_name} {data.pyq_year}; "
                            f"the paper has {pattern.total_questions}.")
        label = f"{exam.short_name} {data.paper.strip()}" if data.paper and data.paper.strip() else exam.short_name
        sections.append((f"{label} {data.pyq_year}", chosen))
        duration = data.duration_minutes or (pattern.duration_minutes if pattern else 60)
        default_title = f"{label} {data.pyq_year} previous-year paper"

    if not any(qs for _, qs in sections):
        raise bad("No published questions match. Publish questions for this exam's syllabus first."
                  if data.whole_bank else "No published questions match. Publish questions tagged for this exam first.")
    if picker.from_other_exams:
        warnings.append(f"{picker.from_other_exams} question(s) come from other exams' banks, matched by syllabus: "
                        "check they suit this exam.")
    skipped = [name for name, qs in sections if not qs]
    if skipped:
        warnings.append(f"Left out empty section(s): {', '.join(skipped)}.")
    sections = [(name, qs) for name, qs in sections if qs]
    # Patterns with sectional timing (CWC) give each section its own clock, when the paper is complete and
    # keeps the pattern's total time.
    section_minutes: dict[str, int] = {}
    blueprint = (pattern.blueprint or {}) if pattern else {}
    if (data.kind == MockTestKind.FULL_LENGTH and blueprint.get("separately_timed") and not skipped
            and duration == pattern.duration_minutes):
        section_minutes = {p["name"]: p["duration_minutes"] for p in blueprint["sections"] if p.get("duration_minutes")}
        if len(section_minutes) != len(sections) or sum(section_minutes.values()) != duration:
            section_minutes = {}

    test = MockTest(
        slug=_slug(data.title or default_title), title=(data.title or default_title).strip(),
        examination_id=exam.id, exam_pattern_id=pattern.id if pattern else None, kind=data.kind,
        subject_id=subject.id if subject else None, topic_id=topic.id if topic else None, pyq_year=data.pyq_year,
        paper=(data.paper or "").strip() or None if data.kind == MockTestKind.PREVIOUS_YEAR else None,
        duration_minutes=duration, instructions=pattern.instructions if pattern else None,
        status=PublishStatus.DRAFT, created_by_id=uuid.UUID(user_id),
    )
    db.add(test)
    db.flush()
    for pos, (name, chosen) in enumerate(sections):
        section = MockTestSection(position=pos, name=name, marking_scheme_id=scheme.id,
                                  duration_minutes=section_minutes.get(name))
        test.sections.append(section)
        for qpos, q in enumerate(chosen):
            section.questions.append(MockTestQuestion(mock_test_id=test.id, question_id=q.id, position=qpos,
                                                      marks=_marks(q, pattern)))
    db.flush()
    if pattern and pattern.total_marks and data.kind == MockTestKind.FULL_LENGTH:
        total = sum((mq.marks for s in test.sections for mq in s.questions), Decimal(0))
        if total != pattern.total_marks:
            warnings.append(f"Total marks are {_n(total)}; the pattern says {_n(pattern.total_marks)}.")
    if pattern and not pattern.is_verified:
        warnings.append("The exam pattern is not yet verified against the official notification.")
    return test, warnings


# ---------------- publish ----------------

def _snapshot(q: Question, names: dict) -> dict:
    return {
        "question_id": str(q.public_id), "code": q.code, "version": q.version, "type": q.type.value,
        "stem": q.stem, "solution": q.solution,
        "options": [{"content": o.content, "is_correct": o.is_correct} for o in sorted(q.options, key=lambda o: o.position)],
        "nat_min": str(q.nat_answer_min) if q.nat_answer_min is not None else None,
        "nat_max": str(q.nat_answer_max) if q.nat_answer_max is not None else None,
        "nat_unit": q.nat_unit, "subject_id": q.subject_id, "subject_name": names["subjects"].get(q.subject_id, ""),
        "topic_id": q.topic_id, "topic_name": names["topics"].get(q.topic_id),
    } | ({"hi": hi} if (hi := hindi_snapshot(q)) else {})


def hindi_snapshot(q: Question) -> dict | None:
    """The question's Hindi version for a test's frozen copy, if it has a complete one (stem and every option)."""
    h = q.hindi or {}
    options = h.get("options") or []
    if not h.get("stem") or len(options) != len(q.options):
        return None
    return {"stem": h["stem"], "options": list(options), "solution": h.get("solution") or None}


def _announce(db: Session, test: MockTest) -> None:
    """Queue a phone notification for a new full-length mock or previous-year paper (not chapter tests, which come
    in dozens, and not demos). Tests published together are sent as one message per exam."""
    if test.demo_of_id or test.kind not in (MockTestKind.FULL_LENGTH, MockTestKind.PREVIOUS_YEAR):
        return
    if test.release_at and clock.aware(test.release_at) > clock.now():
        return
    from app import push
    code = db.scalar(select(Examination.code).where(Examination.id == test.examination_id))
    push.enqueue(db, "test", test.title, f"/student/tests/{test.slug}", exam_code=code)


def change_status(db: Session, test: MockTest, action: str) -> None:
    if action == "publish":
        if test.status != PublishStatus.DRAFT:
            raise bad("Only draft tests can be published.", 409)
        items = [mq for s in test.sections for mq in s.questions]
        if not items:
            raise bad("Add questions before publishing.")
        empty = [s.name for s in test.sections if not s.questions]
        if empty:
            raise bad(f"Remove the empty section(s): {', '.join(empty)}.")
        timed = [s.duration_minutes for s in test.sections if s.duration_minutes]
        if timed and len(timed) != len(test.sections):
            raise bad("Give every section its own time, or none of them.")
        if timed and sum(timed) != test.duration_minutes:
            raise bad(f"The section times add up to {sum(timed)} minutes, but the test lasts "
                      f"{test.duration_minutes} minutes.")
        questions = {q.id: q for q in db.scalars(select(Question).options(selectinload(Question.options))
                                                 .where(Question.id.in_([mq.question_id for mq in items])))}
        unpublished = [questions[mq.question_id].code for mq in items
                       if questions[mq.question_id].status != QuestionStatus.PUBLISHED]
        if unpublished:
            raise bad(f"These questions are not published: {', '.join(unpublished[:10])}.")
        subject_ids = {q.subject_id for q in questions.values()}
        topic_ids = {q.topic_id for q in questions.values() if q.topic_id}
        names = {
            "subjects": dict(db.execute(select(Subject.id, Subject.name).where(Subject.id.in_(subject_ids))).all()),
            "topics": dict(db.execute(select(Topic.id, Topic.name).where(Topic.id.in_(topic_ids))).all())
            if topic_ids else {},
        }
        for mq in items:
            mq.snapshot = _snapshot(questions[mq.question_id], names)
        test.status = PublishStatus.PUBLISHED
        test.published_at = clock.now()
        _announce(db, test)
    elif action == "unpublish":
        if test.status != PublishStatus.PUBLISHED:
            raise bad("This test is not published.", 409)
        if attempt_count(db, test):
            raise bad("Students have taken this test, so it cannot go back to draft. Archive it instead.", 409)
        for s in test.sections:
            for mq in s.questions:
                mq.snapshot = None
        test.status = PublishStatus.DRAFT
        test.published_at = None
        demo.retire_demo(db, test)
    elif action == "archive":
        if test.status == PublishStatus.ARCHIVED:
            raise bad("Already archived.", 409)
        if test.status == PublishStatus.DRAFT:
            raise bad("Delete a draft test instead of archiving it.", 409)
        test.status = PublishStatus.ARCHIVED
        demo.retire_demo(db, test)


def delete(db: Session, test: MockTest) -> None:
    if test.status != PublishStatus.DRAFT or attempt_count(db, test):
        raise bad("Only draft tests that nobody has taken can be deleted.", 409)
    db.delete(test)


# ---------------- output ----------------

def summary(db: Session, test: MockTest, exam: Examination | None = None) -> AdminTestSummary:
    exam = exam or db.get(Examination, test.examination_id)
    items = [mq for s in test.sections for mq in s.questions if mq.removal != "drop"]
    return AdminTestSummary(
        id=test.id, slug=test.slug, title=test.title, exam_code=exam.code, exam_name=exam.short_name,
        kind=test.kind, status=test.status, is_free=test.is_free, duration_minutes=test.duration_minutes,
        question_count=len(items), total_marks=sum((mq.marks for mq in items), Decimal(0)),
        attempt_count=attempt_count(db, test), release_at=test.release_at,
        answer_key_release_at=test.answer_key_release_at, updated_at=test.updated_at or test.created_at,
        demo_of_id=test.demo_of_id, demo_id=db.scalar(select(MockTest.id).where(MockTest.demo_of_id == test.id)),
    )


def to_admin(db: Session, test: MockTest, warnings: list[str] | None = None) -> AdminTest:
    db.refresh(test)
    test = get_test(db, test.id)
    base = summary(db, test)
    ids = [mq.question_id for s in test.sections for mq in s.questions]
    questions = {q.id: q for q in db.scalars(select(Question).where(Question.id.in_(ids)))} if ids else {}
    subject_names = dict(db.execute(select(Subject.id, Subject.name)).all())
    topic_ids = {q.topic_id for q in questions.values() if q.topic_id}
    topic_names = dict(db.execute(select(Topic.id, Topic.name).where(Topic.id.in_(topic_ids))).all()) if topic_ids else {}
    schemes = {s.id: s for s in db.scalars(select(MarkingScheme))}
    sections = []
    for s in test.sections:
        rows = []
        for mq in s.questions:
            q = questions[mq.question_id]
            snap = mq.snapshot or {}
            rows.append(AdminTestQuestion(
                question_id=q.public_id, code=q.code, type=snap.get("type", q.type.value),
                stem=snap.get("stem", q.stem), subject_name=subject_names.get(q.subject_id, ""),
                topic_name=topic_names.get(q.topic_id), question_status=q.status.value,
                is_numerical=q.is_numerical, marks=mq.marks,
                negative_marks_override=mq.negative_marks_override))
        scheme = schemes[s.marking_scheme_id]
        sections.append(AdminSection(name=s.name, marking_scheme_code=scheme.code, marking_scheme_name=scheme.name,
                                     duration_minutes=s.duration_minutes, questions=rows, total_marks=sum((r.marks for r in rows), Decimal(0))))
    subject_code = db.scalar(select(Subject.code).where(Subject.id == test.subject_id)) if test.subject_id else None
    return AdminTest(
        **base.model_dump(), pattern_id=test.exam_pattern_id, subject_code=subject_code, topic_id=test.topic_id,
        pyq_year=test.pyq_year, paper=test.paper, instructions=test.instructions, published_at=test.published_at,
        sections=sections, warnings=warnings or [],
    )


__all__ = ["KIND_LABEL", "create", "generate", "set_sections", "change_status", "delete", "summary", "to_admin",
           "get_test", "update_details", "pattern_for", "exam_by_code"]
