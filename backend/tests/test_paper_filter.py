"""Previous-year generator: picking one paper of an exam that sets several a year."""
from types import SimpleNamespace

from app.mocktests.builder import _paper_questions


def q(ref):
    return SimpleNamespace(pyq_reference=ref)


def refs(qs):
    return [x.pyq_reference for x in qs]


ICAR = [q("Q.1"), q("Q.2"), q("ICAR PG Agronomy 2022, Q.1"), q("ICAR PG Plant Sciences 2022, Q.1")]


def test_named_paper_takes_only_its_questions():
    assert refs(_paper_questions(ICAR, "Agronomy")) == ["ICAR PG Agronomy 2022, Q.1"]
    assert refs(_paper_questions(ICAR, " plant sciences ")) == ["ICAR PG Plant Sciences 2022, Q.1"]


def test_no_paper_takes_the_exams_own_paper():
    assert refs(_paper_questions(ICAR, None)) == ["Q.1", "Q.2"]
    assert refs(_paper_questions(ICAR, "  ")) == ["Q.1", "Q.2"]


def test_no_paper_keeps_all_when_every_reference_names_one():
    bpsc = [q("Paper I, Q.1"), q("Paper II, Q.1")]
    assert refs(_paper_questions(bpsc, None)) == ["Paper I, Q.1", "Paper II, Q.1"]
    assert refs(_paper_questions(bpsc, "Paper II")) == ["Paper II, Q.1"]
    assert refs(_paper_questions(bpsc, "Paper I")) == ["Paper I, Q.1"]
