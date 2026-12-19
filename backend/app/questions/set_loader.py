"""Load a set of new practice questions (JSON) into the question bank.

    python -m app.questions.set_loader ../paper/bank/hydrology.json [--publish] [--dry-run]

For questions that are not from a previous-year paper: questions written from study material,
for example. The file (keep it out of git):

    {"code_prefix": "WRH", "exams": ["GATE_AG", "ICAR_PG"], "source": "ai_generated",
     "questions": [
        {"no": 1, "type": "MCQ", "marks": 1, "subject": "SWCE", "topic": "Hydrology",
         "subtopic": "Runoff estimation", "question": "Text with $LaTeX$", "options": ["...", "...", "...", "..."],
         "answer": "C",                       # MCQ: one letter; MSQ: "A,C"; NAT: [min, max]
         "unit": "mm",                        # NAT only, optional
         "solution": "...", "difficulty": "moderate",
         "kind": "theory",                    # optional: theory or numerical; blank: detected
         "exams": ["BPSC_AE"],                # optional: added to the set's exams
         "source": {"type": "PYQ", "exam": "BPSC_CCE", "year": 2018,
                    "reference": "Q.12"}}]}   # optional: this question's own source (a previous-year paper)

"source" is original or ai_generated (AI-generated questions need a worked solution to be
published, and show an "AI-generated" badge for reviewers). Codes are <code_prefix>-Q001 ...,
so running the file again skips questions already in the bank. Questions are created as drafts;
with --publish they are submitted and published. No test is built: generate tests from the bank.
"""
import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import select

from app.core.db import SessionLocal
from app.models import Question
from app.models.enums import QuestionStatus
from app.questions import service
from app.questions.importer import Catalogue, json_to_rows, parse_row
from app.questions.paper_loader import _admin_id


def exchange_item(qset: dict, q: dict) -> dict:
    exams = list(dict.fromkeys([*qset.get("exams", []), *q.get("exams", [])]))
    item = {
        "exam": exams, "subject": q["subject"], "topic": q.get("topic", ""), "subtopic": q.get("subtopic", ""),
        "type": q["type"], "marks": q["marks"], "question": q["question"], "options": q.get("options", []),
        "explanation": q.get("solution", ""), "difficulty": q.get("difficulty", "moderate"), "kind": q.get("kind", ""),
        "question_id": f"{qset['code_prefix']}-Q{q['no']:03d}", "source": q.get("source") or {"type": qset.get("source", "original")},
    }
    if q["type"] == "NAT":
        lo, hi = q["answer"]
        item["numerical_answer"] = {"min": lo, "max": hi, "unit": q.get("unit")}
    else:
        item["correct_answer"] = [c.strip() for c in str(q["answer"]).split(",")]
    return item


def load(path: Path, *, publish: bool, dry_run: bool) -> int:
    qset = json.loads(path.read_text())
    numbers = [q["no"] for q in qset["questions"]]
    if len(set(numbers)) != len(numbers):
        print("Duplicate question numbers.", file=sys.stderr)
        return 1
    db = SessionLocal()
    try:
        user_id = qset.get("user_id") or _admin_id()
        cat = Catalogue.load(db)
        problems = 0
        made: list[Question] = []
        for q in qset["questions"]:
            code = f"{qset['code_prefix']}-Q{q['no']:03d}"
            existing = db.scalar(select(Question).where(Question.code == code))
            if existing is not None:
                made.append(existing)
                continue
            parsed, errors = parse_row(json_to_rows([exchange_item(qset, q)])[0], cat)
            if errors:
                problems += 1
                print(f"Q.{q['no']}: {' '.join(errors)}", file=sys.stderr)
                continue
            if dry_run:
                continue
            created, warnings = service.create(db, parsed, user_id, note=f"Imported from {path.name}")
            for w in warnings:
                print(f"Q.{q['no']} warning: {w}")
            made.append(created)
        if problems or dry_run:
            db.rollback()
            print(f"{problems} problem(s); nothing saved." if problems else "Dry run: all questions are valid.")
            return 1 if problems else 0
        db.flush()
        if publish:
            for q in made:
                if q.status == QuestionStatus.DRAFT:
                    service.change_status(q, "submit", user_id, None)
                if q.status == QuestionStatus.IN_REVIEW:
                    db.flush()
                    db.refresh(q)
                    service.change_status(q, "publish", user_id, None)
        db.commit()
        published = sum(1 for q in made if q.status == QuestionStatus.PUBLISHED)
        print(f"{len(made)} questions from {path.name} in the bank ({published} published).")
        return 0
    finally:
        db.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", type=Path)
    ap.add_argument("--publish", action="store_true", help="Submit and publish the questions")
    ap.add_argument("--dry-run", action="store_true", help="Check the file; save nothing")
    args = ap.parse_args()
    return load(args.file, publish=args.publish, dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
