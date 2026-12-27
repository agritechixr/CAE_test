"""Option explanations for theory questions: what each option means and why it is right or wrong.

Input: a JSON file {"<question code>": {"options": ["...", ...], "correct": [1], "notes": ["...", null, ...]}}.
"options" and "correct" (positions, from 0) repeat the question as it was when the notes were written, so notes
are never attached to a question that has changed since. The question itself does not change, and the notes are
read from the question bank when a result is shown, so tests that students have already taken get them too.

    python -m app.questions.option_notes notes.json [--dry-run]
"""
import json
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Question
from app.models.enums import QuestionType

MAX_LENGTH = 400


def _key(options: list[tuple[str, bool]]) -> list[tuple[str, bool]]:
    return [(content.strip(), bool(correct)) for content, correct in options]


def check(q: Question, item: dict) -> str | None:
    """Why these notes cannot be used, or None."""
    if q.type == QuestionType.NAT or q.is_numerical:
        return "not a theory question"
    options, correct, notes = item.get("options") or [], item.get("correct") or [], item.get("notes") or []
    if _key([(o, i in correct) for i, o in enumerate(options)]) != _key([(o.content, o.is_correct) for o in q.options]):
        return "the options or the answer have changed since the notes were written"
    if len(notes) != len(options):
        return f"{len(notes)} notes for {len(options)} options"
    if not any(notes):
        return "no notes"
    if any(n is not None and (not isinstance(n, str) or not n.strip() or len(n) > MAX_LENGTH) for n in notes):
        return f"an empty note or one over {MAX_LENGTH} characters"
    return None


def load(db: Session, data: dict[str, dict]) -> dict:
    out = {"saved": 0, "unknown": [], "rejected": {}}
    questions = {q.code: q for q in db.scalars(select(Question).where(Question.code.in_(list(data)))
                                               .options(selectinload(Question.options)))}
    for code, item in data.items():
        q = questions.get(code)
        if q is None:
            out["unknown"].append(code)
        elif problem := check(q, item):
            out["rejected"][code] = problem
        else:
            q.option_notes = [n.strip() if n else None for n in item["notes"]]
            out["saved"] += 1
    return out


def for_snapshots(db: Session, snaps: dict[int, dict]) -> dict[int, list[str | None]]:
    """Notes per question id, for the copies of the questions frozen in a test. Left out when the test's copy has
    other options or another answer than the question now has."""
    found = db.scalars(select(Question).where(Question.id.in_(list(snaps)), Question.option_notes.is_not(None))
                       .options(selectinload(Question.options)))
    return {q.id: q.option_notes for q in found if q.option_notes
            and _key([(o["content"], o["is_correct"]) for o in snaps[q.id].get("options", [])])
            == _key([(o.content, o.is_correct) for o in q.options])}


def main(argv: list[str]) -> None:
    from app.core.db import SessionLocal
    path = next(a for a in argv if not a.startswith("--"))
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    with SessionLocal() as db:
        result = load(db, data)
        if "--dry-run" in argv:
            db.rollback()
        else:
            db.commit()
    print(json.dumps(result, ensure_ascii=False, indent=1), "(dry run)" if "--dry-run" in argv else "(saved)")


if __name__ == "__main__":
    main(sys.argv[1:])
