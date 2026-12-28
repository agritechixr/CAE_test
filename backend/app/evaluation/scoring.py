"""Question-level scoring driven entirely by MarkingScheme.rules.

Arithmetic uses Fraction so that e.g. three wrong 1-mark GATE MCQs cost
exactly 1 mark (not 0.9999). Round only when storing (see to_decimal).

Rules per question type (all keys optional):
    negative_fraction: "1/3" | "0.25" | ...   share of the question's marks deducted
    negative_marks:    "1"                    absolute deduction (wins over fraction)
    partial (MSQ):     "none" | "proportional"
        none          - full marks only for the exact correct set
        proportional  - if no wrong option is chosen, marks x chosen/total correct
    skip_choice (MCQ): true    one more choice after the last option, "not attempted": 0 marks
    blank_marks (MCQ): "1/3"   absolute deduction when nothing at all is marked
"""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import Any

from app.models.enums import QuestionType


@dataclass(frozen=True)
class AnswerKey:
    type: QuestionType
    marks: Fraction | Decimal | int
    correct_option_ids: frozenset[int] = field(default_factory=frozenset)
    nat_min: Decimal | None = None
    nat_max: Decimal | None = None
    negative_override: Decimal | None = None
    skip_position: int | None = None  # position of the "not attempted" choice, when the paper has one


@dataclass(frozen=True)
class StudentAnswer:
    selected_option_ids: frozenset[int] = field(default_factory=frozenset)
    nat_value: Decimal | None = None


@dataclass(frozen=True)
class Outcome:
    attempted: bool
    is_correct: bool | None  # None when not attempted
    marks: Fraction


def _frac(value: Any) -> Fraction:
    return Fraction(str(value)) if not isinstance(value, Fraction) else value


def negative_marks(key: AnswerKey, rule: Mapping[str, Any]) -> Fraction:
    if key.negative_override is not None:
        return _frac(key.negative_override)
    if rule.get("negative_marks") is not None:
        return _frac(rule["negative_marks"])
    return _frac(key.marks) * _frac(rule.get("negative_fraction", "0"))


def blank_marks(key: AnswerKey, rule: Mapping[str, Any]) -> Fraction:
    return _frac(rule.get("blank_marks", "0")) if key.type is QuestionType.MCQ else Fraction(0)


def score_question(key: AnswerKey, answer: StudentAnswer | None, rules: Mapping[str, Any]) -> Outcome:
    rule = rules.get(key.type.value, {})
    marks = _frac(key.marks)
    penalty = -negative_marks(key, rule)

    if key.type is QuestionType.NAT:
        if answer is None or answer.nat_value is None:
            return Outcome(False, None, Fraction(0))
        if key.nat_min is None or key.nat_max is None:
            raise ValueError("NAT answer key needs nat_min and nat_max")
        ok = key.nat_min <= answer.nat_value <= key.nat_max
        return Outcome(True, ok, marks if ok else penalty)

    selected = answer.selected_option_ids if answer else frozenset()
    if not selected:
        return Outcome(False, None, -blank_marks(key, rule))
    if key.skip_position is not None and selected == {key.skip_position}:
        return Outcome(False, None, Fraction(0))
    correct = key.correct_option_ids
    if not correct:
        raise ValueError("MCQ/MSQ answer key needs at least one correct option")

    if key.type is QuestionType.MCQ:
        ok = len(selected) == 1 and selected <= correct
        return Outcome(True, ok, marks if ok else penalty)

    # MSQ
    if selected == correct:
        return Outcome(True, True, marks)
    if rule.get("partial", "none") == "proportional" and selected <= correct:
        return Outcome(True, False, marks * Fraction(len(selected), len(correct)))
    return Outcome(True, False, penalty)


def total(outcomes: Iterable[Outcome]) -> Fraction:
    return sum((o.marks for o in outcomes), Fraction(0))


def to_decimal(value: Fraction, places: int = 4) -> Decimal:
    q = Decimal(1).scaleb(-places)
    return (Decimal(value.numerator) / Decimal(value.denominator)).quantize(q, rounding=ROUND_HALF_UP)
