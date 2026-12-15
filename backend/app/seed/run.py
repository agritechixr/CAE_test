"""Idempotent seeding: python -m app.seed.run

Safe to run repeatedly; rows are matched by their codes and updated in place.
"""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Examination, ExaminationSubject, ExamPattern, MarkingScheme, Subject, Topic
from app.seed.data import EXAMINATIONS, MARKING_SCHEMES, SUBJECTS


def slug(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", text.upper()).strip("_")[:60]


def _upsert(db: Session, model, where: dict, values: dict):
    obj = db.scalars(select(model).filter_by(**where)).one_or_none()
    if obj is None:
        obj = model(**where, **values)
        db.add(obj)
    else:
        for k, v in values.items():
            setattr(obj, k, v)
    db.flush()
    return obj


def seed(db: Session) -> None:
    schemes = {
        s["code"]: _upsert(db, MarkingScheme, {"code": s["code"]}, {"name": s["name"], "rules": s["rules"]})
        for s in MARKING_SCHEMES
    }

    subjects: dict[str, Subject] = {}
    for order, (code, name, topics) in enumerate(SUBJECTS):
        subj = _upsert(db, Subject, {"code": code}, {"name": name, "display_order": order})
        subjects[code] = subj
        for t_order, (t_name, subtopics) in enumerate(topics):
            topic = _upsert(
                db, Topic, {"subject_id": subj.id, "code": slug(t_name)},
                {"name": t_name, "display_order": t_order, "parent_id": None},
            )
            for s_order, s_name in enumerate(subtopics):
                _upsert(
                    db, Topic, {"subject_id": subj.id, "code": slug(f"{t_name} {s_name}")},
                    {"name": s_name, "display_order": s_order, "parent_id": topic.id},
                )

    for order, ex in enumerate(EXAMINATIONS):
        exam = _upsert(db, Examination, {"code": ex["code"]}, {
            "name": ex["name"], "short_name": ex["short_name"], "conducting_body": ex["conducting_body"],
            "description": ex["description"], "is_active": ex.get("is_active", True), "display_order": order,
        })
        for s_order, s_code in enumerate(ex["subjects"]):
            _upsert(db, ExaminationSubject, {"examination_id": exam.id, "subject_id": subjects[s_code].id}, {
                "display_order": s_order, "weightage_percent": ex["weightage"].get(s_code),
            })
        for p in ex["patterns"]:
            # Never overwrite a pattern an admin has already verified.
            existing = db.scalars(select(ExamPattern).filter_by(
                examination_id=exam.id, effective_from_year=p["effective_from_year"])).one_or_none()
            if existing is not None and existing.is_verified:
                continue
            values = {k: v for k, v in p.items() if k not in ("marking_scheme", "effective_from_year")}
            values["marking_scheme_id"] = schemes[p["marking_scheme"]].id
            _upsert(db, ExamPattern, {"examination_id": exam.id,
                                      "effective_from_year": p["effective_from_year"]}, values)


def main() -> None:
    from app.core.db import SessionLocal

    with SessionLocal() as db, db.begin():
        seed(db)
    print("Seed complete.")


if __name__ == "__main__":
    main()
