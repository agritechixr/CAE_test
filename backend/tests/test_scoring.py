from decimal import Decimal
from fractions import Fraction

import pytest

from app.evaluation.scoring import AnswerKey, StudentAnswer, score_question, to_decimal, total
from app.models.enums import QuestionType as T

GATE = {"MCQ": {"negative_fraction": "1/3"}, "MSQ": {"partial": "none"}, "NAT": {}}
ICAR = {"MCQ": {"negative_marks": "1"}}
PARTIAL = {"MSQ": {"partial": "proportional", "negative_fraction": "1/2"}}

mcq1 = AnswerKey(T.MCQ, 1, frozenset({2}))
mcq2 = AnswerKey(T.MCQ, 2, frozenset({2}))
msq = AnswerKey(T.MSQ, 2, frozenset({1, 3}))
nat = AnswerKey(T.NAT, 2, nat_min=Decimal("12.40"), nat_max=Decimal("12.60"))


def ans(*ids):
    return StudentAnswer(selected_option_ids=frozenset(ids))


def test_gate_mcq():
    assert score_question(mcq1, ans(2), GATE).marks == 1
    assert score_question(mcq1, ans(1), GATE).marks == Fraction(-1, 3)
    assert score_question(mcq2, ans(1), GATE).marks == Fraction(-2, 3)
    assert score_question(mcq1, None, GATE).attempted is False


def test_three_wrong_one_mark_mcqs_cost_exactly_one():
    outs = [score_question(mcq1, ans(0), GATE) for _ in range(3)]
    assert total(outs) == -1
    assert to_decimal(total(outs)) == Decimal("-1.0000")


def test_mcq_with_two_options_selected_is_wrong():
    assert score_question(mcq1, ans(2, 3), GATE).is_correct is False


def test_icar_absolute_negative():
    four = AnswerKey(T.MCQ, 4, frozenset({0}))
    assert score_question(four, ans(1), ICAR).marks == -1
    assert score_question(four, ans(0), ICAR).marks == 4


def test_gate_msq_no_partial_no_negative():
    assert score_question(msq, ans(1, 3), GATE).marks == 2
    assert score_question(msq, ans(1), GATE).marks == 0
    assert score_question(msq, ans(1, 2), GATE).marks == 0


def test_msq_proportional_partial():
    assert score_question(msq, ans(1), PARTIAL).marks == 1
    assert score_question(msq, ans(1, 2), PARTIAL).marks == -1


def test_nat_range_inclusive():
    assert score_question(nat, StudentAnswer(nat_value=Decimal("12.4")), GATE).is_correct
    assert score_question(nat, StudentAnswer(nat_value=Decimal("12.61")), GATE).marks == 0
    assert score_question(nat, StudentAnswer(), GATE).attempted is False


def test_question_override_beats_scheme():
    key = AnswerKey(T.MCQ, 1, frozenset({0}), negative_override=Decimal("0"))
    assert score_question(key, ans(1), GATE).marks == 0


def test_bad_key_raises():
    with pytest.raises(ValueError):
        score_question(AnswerKey(T.MCQ, 1), ans(0), GATE)
