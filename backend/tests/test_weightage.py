"""Full-length tests follow the subject weightage inside a section."""
from types import SimpleNamespace

from app.mocktests.builder import _quotas, _weights
from app.schemas.mocktests import GenerateIn

CWC = SimpleNamespace(total_marks=200, total_questions=200)
PROFESSIONAL = {"name": "Professional Knowledge", "questions": 100, "marks": 100,
                "subject_codes": ["BASIC_AGRI", "BIOTECH", "ENTOMOLOGY", "CHEMISTRY"]}
CWC_WEIGHTS = {"BASIC_AGRI": 15, "BIOTECH": 10, "ENTOMOLOGY": 15, "CHEMISTRY": 10, "ENGLISH": 12.5}


def test_cwc_professional_knowledge_follows_the_advertised_shares():
    assert _quotas(PROFESSIONAL, PROFESSIONAL["subject_codes"], CWC_WEIGHTS, CWC) == {
        "BASIC_AGRI": 30, "BIOTECH": 20, "ENTOMOLOGY": 30, "CHEMISTRY": 20}


def test_partly_weighted_section_leaves_the_rest_to_other_subjects():
    gate = SimpleNamespace(total_marks=100, total_questions=65)
    technical = {"name": "Agricultural Engineering", "questions": 55, "marks": 85,
                 "subject_codes": ["ENGG_MATH", "FARM_MACHINERY", "SWCE", "IDE"]}
    assert _quotas(technical, technical["subject_codes"], {"GA": 15, "ENGG_MATH": 13}, gate) == {"ENGG_MATH": 8}


def test_shares_always_add_up_to_the_section():
    weights = {"BASIC_AGRI": 1, "BIOTECH": 1, "ENTOMOLOGY": 1}
    part = dict(PROFESSIONAL, subject_codes=["BASIC_AGRI", "BIOTECH", "ENTOMOLOGY"])
    q = _quotas(part, part["subject_codes"], weights, CWC)
    assert sum(q.values()) == 100 and sorted(q.values()) == [33, 33, 34]


def test_no_weights_or_one_subject_means_no_quotas():
    assert _quotas(PROFESSIONAL, PROFESSIONAL["subject_codes"], {}, CWC) is None
    single = {"name": "English", "questions": 25, "marks": 25, "subject_codes": ["ENGLISH"]}
    assert _quotas(single, ["ENGLISH"], CWC_WEIGHTS, CWC) is None


def test_request_weights_replace_the_exams_and_can_be_switched_off():
    data = GenerateIn(exam_code="cwc_mt_tech", weightage={"basic_agri": 40, "BIOTECH": 0})
    assert _weights(None, None, data) == {"BASIC_AGRI": 40.0}
    assert _weights(None, None, GenerateIn(exam_code="CWC_MT_TECH", use_weightage=False)) == {}
