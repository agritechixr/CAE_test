"""Load a transcribed previous-year paper (JSON) into the question bank and build its test.

    python -m app.questions.paper_loader ../paper/gate/json/2022.json [--publish] [--free]

The paper file (kept out of git with the papers themselves):

    {"exam": "GATE_AG", "year": 2022, "pdf": "../paper/gate/2022.pdf", "duration_minutes": 180,
     "code_prefix": "GATEAG22",
     "sections": [{"name": "General Aptitude", "from": 1, "to": 10},
                  {"name": "Agricultural Engineering", "from": 11, "to": 65}],
     "questions": [
        {"no": 1, "type": "MCQ", "marks": 1, "subject": "GA", "topic": "Verbal Aptitude", "subtopic": "",
         "question": "Text with $LaTeX$ and {fig1}", "options": ["...", "...", "...", "..."],
         "answer": "C",                       # MCQ: one letter; MSQ: "A,C"; NAT: [min, max]
         "unit": "kW",                        # NAT only, optional
         "figures": [{"page": 4, "clip": [x0, y0, x1, y1]}],   # PDF points, page counted from 1
         "solution": "...", "difficulty": "moderate"}]}

Optional keys: "title" (needed when an exam has several papers a year, e.g. Paper I and II:
tests are then told apart by title), "marking_scheme" (a scheme code such as NO_NEGATIVE;
default: the exam pattern's scheme) and "instructions" (shown before the test starts) and
"reference_prefix" (e.g. "Paper I, " before each question's "Q.n" source reference).

{figN} in the question or an option is replaced by the cropped picture. Questions are
created with stable codes (<code_prefix>-Q01 ...), so running the file again skips
questions already in the bank. With --publish the questions are published and the test
is built (two sections, the exam's marking scheme) and published.
"""
import argparse
import json
import re
import sys
import uuid
from decimal import Decimal
from pathlib import Path

import pymupdf
from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models import MockTest, MockTestQuestion, MockTestSection, Question
from app.models.enums import MockTestKind, PublishStatus, QuestionStatus
from app.mocktests import builder
from app.questions import media, service
from app.questions.validation import check_structure
from app.questions.importer import Catalogue, json_to_rows, parse_row

FIG = re.compile(r"\{fig(\d+)\}")
IMPORTER_ID = uuid.uuid5(uuid.NAMESPACE_URL, "agri-exam:paper-loader")


def crop(doc: pymupdf.Document, fig: dict, media_dir: str) -> str:
    page = doc[int(fig["page"]) - 1]
    clip = pymupdf.Rect(*fig["clip"]) if fig.get("clip") else page.rect
    # annots=False: some papers carry a reader's pen marks (ticked answers) as annotations.
    png = page.get_pixmap(clip=clip, dpi=int(fig.get("dpi", 160)), annots=False).tobytes("png")
    key, _ = media.save(media_dir, png)
    return f"/api/v1/media/{key}"


def with_figures(text: str, urls: list[str]) -> str:
    def sub(m: re.Match) -> str:
        n = int(m.group(1))
        return f"\n\n![Figure]({urls[n - 1]})\n\n" if 0 < n <= len(urls) else m.group(0)
    return FIG.sub(sub, text).strip()


def exchange_item(paper: dict, q: dict, urls: list[str]) -> dict:
    """One transcribed question -> the importer's JSON exchange format."""
    item = {
        "exam": [paper["exam"]], "subject": q["subject"], "topic": q.get("topic", ""),
        "subtopic": q.get("subtopic", ""), "type": q["type"], "marks": q["marks"],
        "question": with_figures(q["question"], urls),
        "options": [with_figures(o, urls) for o in q.get("options", [])],
        "explanation": q.get("solution", ""), "difficulty": q.get("difficulty", "moderate"), "kind": q.get("kind", ""),
        "question_id": f"{paper['code_prefix']}-Q{q['no']:02d}",
        "source": {"type": "PYQ", "exam": paper["exam"], "year": paper["year"],
                   "reference": f"{paper.get('reference_prefix', '')}Q.{q['no']}"},
    }
    if q["type"] == "NAT":
        lo, hi = q["answer"]
        item["numerical_answer"] = {"min": lo, "max": hi, "unit": q.get("unit")}
    else:
        item["correct_answer"] = [c.strip() for c in str(q["answer"]).split(",")]
    return item


def load(path: Path, *, publish: bool, free: bool, dry_run: bool) -> int:
    paper = json.loads(path.read_text())
    settings = get_settings()
    numbers = [q["no"] for q in paper["questions"]]
    if len(set(numbers)) != len(numbers):
        print("Duplicate question numbers.", file=sys.stderr)
        return 1
    pdf = pymupdf.open((path.parent / paper["pdf"]).resolve()) if not Path(paper["pdf"]).is_absolute() \
        else pymupdf.open(paper["pdf"])
    db = SessionLocal()
    try:
        user_id = paper.get("user_id") or _admin_id()
        cat = Catalogue.load(db)
        problems = no_solution = 0
        made: dict[int, Question] = {}
        for q in paper["questions"]:
            code = f"{paper['code_prefix']}-Q{q['no']:02d}"
            existing = db.scalar(select(Question).where(Question.code == code))
            if existing is not None:
                made[q["no"]] = existing
                continue
            urls = [] if dry_run else [crop(pdf, f, settings.media_dir) for f in q.get("figures", [])]
            row = json_to_rows([exchange_item(paper, q, urls or ["#"] * len(q.get("figures", [])))])[0]
            parsed, errors = parse_row(row, cat)
            if not errors and parsed is not None:
                errors = check_structure(parsed)  # the same rules saving applies, so --dry-run catches them too
            if errors:
                problems += 1
                print(f"Q.{q['no']}: {' '.join(errors)}", file=sys.stderr)
                continue
            if dry_run:
                continue
            created, warnings = service.create(db, parsed, user_id, note=f"Imported from {path.name}")
            for w in warnings:
                if w.startswith("No solution yet"):
                    no_solution += 1
                else:
                    print(f"Q.{q['no']} warning: {w}")
            made[q["no"]] = created
        if problems or dry_run:
            db.rollback()
            print(f"{problems} problem(s); nothing saved." if problems else "Dry run: all questions are valid.")
            return 1 if problems else 0
        db.flush()
        print(f"{len(made)} questions in the bank for {paper['exam']} {paper['year']}"
              + (f" ({no_solution} new ones without a written solution)." if no_solution else "."))
        if publish:
            for q in made.values():
                if q.status == QuestionStatus.DRAFT:
                    service.change_status(q, "submit", user_id, None)
                if q.status == QuestionStatus.IN_REVIEW:
                    db.flush()
                    db.refresh(q)
                    service.change_status(q, "publish", user_id, None)
            db.flush()
            test = build_test(db, paper, made, user_id, free=free)
            if test is not None:
                print(f"Test {test.title!r} published ({sum(len(s.questions) for s in test.sections)} questions).")
        db.commit()
        return 0
    finally:
        db.close()


def build_test(db, paper: dict, made: dict[int, Question], user_id: str, *, free: bool) -> MockTest | None:
    exam = builder.exam_by_code(db, paper["exam"])
    title = paper.get("title") or f"{exam.short_name} {paper['year']} previous-year paper"
    same = [MockTest.examination_id == exam.id, MockTest.kind == MockTestKind.PREVIOUS_YEAR,
            MockTest.pyq_year == paper["year"], MockTest.status != PublishStatus.ARCHIVED]
    if paper.get("title"):  # exams with several papers a year (e.g. Paper I and II) are told apart by title
        same.append(MockTest.title == title)
    existing = db.scalar(select(MockTest).where(*same))
    if existing is not None:
        print(f"A {exam.short_name} {paper['year']} paper test already exists ({existing.title!r}); left as it is.")
        return None
    pattern = builder.pattern_for(db, exam, None)
    scheme = (builder.scheme_by_code(db, paper["marking_scheme"]) if paper.get("marking_scheme")
              else builder.default_scheme(db, pattern))
    test = MockTest(
        slug=builder._slug(title), title=title, examination_id=exam.id,
        exam_pattern_id=pattern.id if pattern else None, kind=MockTestKind.PREVIOUS_YEAR,
        pyq_year=paper["year"], duration_minutes=paper.get("duration_minutes", 180),
        instructions=paper.get("instructions") or (pattern.instructions if pattern else None),
        status=PublishStatus.DRAFT, is_free=free, created_by_id=uuid.UUID(user_id),
    )
    db.add(test)
    db.flush()
    sections = paper.get("sections") or [{"name": f"{exam.short_name} {paper['year']}", "from": 1, "to": 10**6}]
    for pos, part in enumerate(sections):
        section = MockTestSection(position=pos, name=part["name"], marking_scheme_id=scheme.id)
        test.sections.append(section)
        chosen = [made[n] for n in sorted(made) if part["from"] <= n <= part["to"]]
        for qpos, q in enumerate(chosen):
            section.questions.append(MockTestQuestion(
                mock_test_id=test.id, question_id=q.id, position=qpos, marks=Decimal(str(q.default_marks))))
    db.flush()
    builder.change_status(db, test, "publish")
    return test


def _admin_id() -> str:
    """The first admin account, or a fixed id that marks the questions as imported by this tool."""
    from app.auth.deps import get_user_store
    admins = [u for u in get_user_store().all() if u.role == "admin" and u.is_active]
    return str(admins[0].id) if admins else str(IMPORTER_ID)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paper", type=Path)
    ap.add_argument("--publish", action="store_true", help="publish the questions and build the test")
    ap.add_argument("--free", action="store_true", help="make the test free for every signed-in student")
    ap.add_argument("--dry-run", action="store_true", help="check every question without saving")
    args = ap.parse_args()
    return load(args.paper, publish=args.publish, free=args.free, dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
