"""Load Hindi versions of questions (Hindi medium) and add them to the published tests that use those questions.

Input: a JSON file {"<question code>": {"stem": "...", "options": ["...", ...], "solution": "..." (optional)}}.
The options must be in the same order as the English ones. English stays the reference text; nothing about the
question itself (wording, options, answer) changes, so this is safe for tests that students have already taken.

    python -m app.questions.hindi_loader hindi.json [--dry-run]
"""
import json
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import MockTestQuestion, Question


def check(q: Question, h: dict) -> str | None:
    """Why this Hindi version cannot be used, or None."""
    if not isinstance(h, dict) or not str(h.get("stem", "")).strip():
        return "no Hindi question text"
    options = h.get("options") or []
    if len(options) != len(q.options):
        return f"{len(options)} Hindi options for {len(q.options)} English ones"
    if any(not str(o).strip() for o in options) or len({str(o).strip() for o in options}) != len(options):
        return "an empty or repeated Hindi option"
    return None


def load(db: Session, data: dict[str, dict]) -> dict:
    out = {"saved": 0, "unknown": [], "rejected": {}, "test_copies": 0}
    questions = {q.code: q for q in db.scalars(select(Question).where(Question.code.in_(list(data)))
                                               .options(selectinload(Question.options)))}
    from app.mocktests.builder import hindi_snapshot
    saved: dict[str, dict] = {}
    for code, h in data.items():
        q = questions.get(code)
        if q is None:
            out["unknown"].append(code)
            continue
        problem = check(q, h)
        if problem:
            out["rejected"][code] = problem
            continue
        q.hindi = {"stem": h["stem"].strip(), "options": [str(o).strip() for o in h["options"]],
                   **({"solution": h["solution"].strip()} if str(h.get("solution") or "").strip() else {})}
        saved[code] = hindi_snapshot(q)
        out["saved"] += 1
    # Published tests keep a frozen copy of each question: add the Hindi version to those copies too.
    if saved:
        ids = [questions[c].id for c in saved]
        for mq in db.scalars(select(MockTestQuestion).where(MockTestQuestion.question_id.in_(ids))):
            snap = mq.snapshot
            if snap and snap.get("code") in saved and saved[snap["code"]]:
                if len(saved[snap["code"]]["options"]) != len(snap.get("options", [])):
                    continue  # the test froze an older version of the question
                mq.snapshot = {**snap, "hi": saved[snap["code"]]}  # new dict so the JSON column is saved
                out["test_copies"] += 1
    return out


def main(argv: list[str]) -> None:
    from app.core.db import SessionLocal
    path = next(a for a in argv if not a.startswith("--"))
    data = json.load(open(path, encoding="utf-8"))
    with SessionLocal() as db:
        result = load(db, data)
        if "--dry-run" in argv:
            db.rollback()
        else:
            db.commit()
    print(json.dumps(result, ensure_ascii=False, indent=1), "(dry run)" if "--dry-run" in argv else "(saved)")


if __name__ == "__main__":
    main(sys.argv[1:])
