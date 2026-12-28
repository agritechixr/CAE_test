"""Marking rules an exam sets for its paper, applied while a test runs. Nothing is stored: tests, questions and
marking schemes in the database stay as they are.

BPSC, Bihar Agriculture Service (advertisement 17 to 21/2026, page 3): five choices A to E. E means "I do not want to
answer" and costs nothing. A question with none of the five marked loses 1/3 mark. No cut is given for a wrong answer.
  * full mocks: choice E and the 1/3 cut for a blank question;
  * chapter tests: no cut for a wrong answer, and no choice E.
Previous-year papers keep the rule of their own booklet.
"""
import re
from collections.abc import Mapping
from typing import Any

from app.models import MockTest
from app.models.enums import MockTestKind

BPSC = "BPSC_AE"
BLANK_CUT = "1/3"  # of one mark, as the notice says, whatever the question carries

# Tests students had opened before this rule: they keep the marking they were taken with.
OPENED_BEFORE = frozenset({
    "bpsc-ae-paper-1-full-length-mock-test-1-5c98f4",
    "bpsc-general-hindi-full-test-2-316369",
    "agricultural-drainage-design-practice-test-bpsc-ae-e8c5f1",
    "surveying-and-levelling-2-practice-test-bpsc-ae-342e56",
    "farm-machinery-mixed-practice-set-bpsc-ae-e32ed1",
    "food-packaging-shelf-life-and-functions-of-packaging-practice-test-bpsc-ae-82f520",
})


def applies(test: MockTest, exam_code: str) -> bool:
    return (exam_code == BPSC and test.slug not in OPENED_BEFORE
            and test.kind in (MockTestKind.FULL_LENGTH, MockTestKind.TOPIC_WISE))


def rules(test: MockTest, exam_code: str, stored: Mapping[str, Any]) -> dict[str, Any]:
    """The marking to use for a section of this test: a copy, never the stored scheme itself."""
    out = dict(stored)
    if applies(test, exam_code):
        out["MCQ"] = {"skip_choice": True, "blank_marks": BLANK_CUT} if test.kind == MockTestKind.FULL_LENGTH else {}
    return out


def instructions(test: MockTest, exam_code: str) -> str | None:
    """The test's instructions without the sentences that no longer fit its marking."""
    text = test.instructions
    if not text or not applies(test, exam_code):
        return text
    text = text.replace(" with ⅓ mark deducted for a wrong answer", " with no mark cut for a wrong answer")
    if test.kind == MockTestKind.FULL_LENGTH:
        text = text.replace("कोई ऋणात्मक अंकन नहीं", "गलत उत्तर पर कोई कटौती नहीं")
        text = text.replace("no negative marking", "no mark cut for a wrong answer")
        text = re.sub(r"No marks are cut for a wrong answer in this practice test; check the marking rule in the "
                      r"official notice of your exam\.", "No marks are cut for a wrong answer.", text)
    return text
