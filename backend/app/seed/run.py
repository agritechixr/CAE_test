"""Idempotent seeding: python -m app.seed.run

Safe to run repeatedly; rows are matched by their codes and updated in place.
"""
import hashlib
import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    ExamCategory,
    Examination,
    ExaminationSubject,
    ExamPattern,
    MarkingScheme,
    MockTest,
    Question,
    Subject,
    SyllabusDocument,
    Topic,
    TopicLink,
)
from app.seed.crosswalk import CROSSWALK, REFERENCE_SUBJECTS
from app.seed.data import EXAM_CATEGORIES, EXAMINATIONS, MARKING_SCHEMES, SUBJECTS


def slug(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", text.upper()).strip("_")[:60]


def topic_code(topic: str, subtopic: str | None = None) -> str:
    """Stable code from the name(s). Subtopics get a short hash so long names never collide."""
    if subtopic is None:
        if topic.isascii():
            return slug(topic)
        # Hindi and other scripts slug to little or nothing: add a hash to keep codes unique.
        digest = hashlib.sha1(topic.encode()).hexdigest()[:8]
        return f"{slug(topic)[:51]}_{digest}" if slug(topic) else f"T_{digest}"
    digest = hashlib.sha1(f"{topic}/{subtopic}".encode()).hexdigest()[:8]
    return f"{slug(subtopic)[:51]}_{digest}"


def _remove_stale_topics(db: Session, subject: Subject, keep_ids: set[int]) -> None:
    """Delete seeded topics no longer in the seed data, unless a question or mock test uses them.

    Topics added or edited in the admin catalogue are never removed here.
    """
    used = set(db.scalars(select(Question.topic_id).where(Question.topic_id.is_not(None))))
    used |= set(db.scalars(select(MockTest.topic_id).where(MockTest.topic_id.is_not(None))))
    stale = db.scalars(select(Topic).where(Topic.subject_id == subject.id, Topic.id.not_in(keep_ids),
                                          Topic.admin_edited.is_(False))).all()
    # Subtopics first, so their parents can then be removed.
    for t in sorted(stale, key=lambda t: t.parent_id is None):
        has_children = db.scalar(select(func.count()).select_from(Topic).where(Topic.parent_id == t.id))
        if t.id in used or has_children:
            print(f"Kept outdated topic {subject.code}/{t.name}: still in use; move its questions first.")
            continue
        db.delete(t)
        db.flush()


def _upsert(db: Session, model, where: dict, values: dict):
    obj = db.scalars(select(model).filter_by(**where)).one_or_none()
    if obj is None:
        obj = model(**where, **values)
        db.add(obj)
    elif getattr(obj, "admin_edited", False):
        return obj  # changed in the admin catalogue: keep the admin's version
    else:
        for k, v in values.items():
            setattr(obj, k, v)
    db.flush()
    return obj


def _sync_exam_subjects(db: Session, exam: Examination, ex: dict, subjects: dict[str, Subject]) -> None:
    # Technical subjects first, then General Hindi / General Studies at the bottom.
    all_subjects = [(c, False) for c in ex["subjects"]] + [(c, True) for c in ex.get("general_subjects", [])]
    for s_order, (s_code, general) in enumerate(all_subjects):
        _upsert(db, ExaminationSubject, {"examination_id": exam.id, "subject_id": subjects[s_code].id}, {
            "display_order": s_order, "weightage_percent": ex["weightage"].get(s_code), "is_general": general,
        })
    listed = [subjects[c].id for c, _ in all_subjects]
    for link in db.scalars(select(ExaminationSubject).where(
            ExaminationSubject.examination_id == exam.id, ExaminationSubject.subject_id.not_in(listed))):
        db.delete(link)


def _sync_topic_links(db: Session, subjects: dict[str, Subject]) -> None:
    """Rebuild the syllabus crosswalk (topic_links) from app/seed/crosswalk.py."""
    def find(subject_code: str, topic: str, subtopic: str | None = None) -> Topic:
        if subject_code not in subjects:
            raise ValueError(f"Crosswalk: unknown subject {subject_code}")
        found = db.scalars(select(Topic).where(Topic.subject_id == subjects[subject_code].id,
                                               Topic.code == topic_code(topic, subtopic))).one_or_none()
        if found is None:
            raise ValueError(f"Crosswalk: unknown topic {subject_code}/{topic}" + (f"/{subtopic}" if subtopic else ""))
        return found

    missing = [code for code in REFERENCE_SUBJECTS if code not in subjects]
    if missing:
        raise ValueError(f"Crosswalk: unknown reference subjects {missing}")
    pairs: set[tuple[int, int]] = set()
    for s_code, topics in CROSSWALK.items():
        if s_code in REFERENCE_SUBJECTS:
            raise ValueError(f"Crosswalk: {s_code} is a reference subject and cannot have links")
        for t_name, paths in topics.items():
            # A key is a topic name, or "Topic/Subtopic" to link one subtopic (names may contain " / " too).
            try:
                source = find(s_code, t_name)
            except ValueError:
                if "/" not in t_name:
                    raise
                source = find(s_code, *t_name.split("/", 1))
            for path in paths:
                parts = path.split("/")
                if len(parts) not in (2, 3) or parts[0] not in REFERENCE_SUBJECTS:
                    raise ValueError(f"Crosswalk: bad path {path!r} under {s_code}/{t_name}")
                pairs.add((source.id, find(*parts).id))
    db.query(TopicLink).delete()
    db.flush()
    db.add_all(TopicLink(topic_id=a, linked_topic_id=b) for a, b in sorted(pairs))
    db.flush()


def _seed_subject(db: Session, order: int, code: str, name: str, topics: list, *rest) -> Subject:
    subj = _upsert(db, Subject, {"code": code}, {
        "name": name, "display_order": order, "description": rest[0] if rest else None,
    })
    keep: set[int] = set()
    for t_order, (t_name, subtopics) in enumerate(topics):
        topic = _upsert(
            db, Topic, {"subject_id": subj.id, "code": topic_code(t_name)},
            {"name": t_name, "display_order": t_order, "parent_id": None},
        )
        keep.add(topic.id)
        for s_order, s_name in enumerate(subtopics):
            sub = _upsert(
                db, Topic, {"subject_id": subj.id, "code": topic_code(t_name, s_name)},
                {"name": s_name, "display_order": s_order, "parent_id": topic.id},
            )
            keep.add(sub.id)
    _remove_stale_topics(db, subj, keep)
    return subj


def _seed_exam(db: Session, order: int, ex: dict, categories: dict[str, ExamCategory], subjects: dict[str, Subject],
               schemes: dict[str, MarkingScheme]) -> Examination:
    exam = _upsert(db, Examination, {"code": ex["code"]}, {
        "category_id": categories[ex["category"]].id,
        "name": ex["name"], "short_name": ex["short_name"], "conducting_body": ex["conducting_body"],
        "description": ex["description"], "is_active": ex.get("is_active", True), "display_order": order,
    })
    if not exam.admin_edited:  # otherwise its subject list is managed in the admin catalogue
        _sync_exam_subjects(db, exam, ex, subjects)
    for doc in ex.get("syllabus_documents", []):
        _upsert(db, SyllabusDocument, {"examination_id": exam.id, "url": doc["url"]}, {
            "title": doc["title"], "year": doc["year"], "source_note": doc.get("source_note"),
        })
    for p_order, p in enumerate(ex["patterns"]):
        key = {"examination_id": exam.id, "effective_from_year": p["effective_from_year"], "name": p["name"]}
        # Never overwrite a pattern an admin has already verified.
        existing = db.scalars(select(ExamPattern).filter_by(**key)).one_or_none()
        if existing is not None and existing.is_verified:
            continue
        values = {k: v for k, v in p.items() if k not in ("marking_scheme", "effective_from_year", "name")}
        values["marking_scheme_id"] = schemes[p["marking_scheme"]].id
        values["display_order"] = p_order
        values.setdefault("is_active", True)
        _upsert(db, ExamPattern, key, values)
    # Papers dropped or renamed in the seed data are hidden, not deleted (mock tests may use them).
    listed_papers = {(p["effective_from_year"], p["name"]) for p in ex["patterns"]}
    for old in db.scalars(select(ExamPattern).where(ExamPattern.examination_id == exam.id,
                                                    ExamPattern.is_active, ExamPattern.is_verified.is_(False))):
        if (old.effective_from_year, old.name) not in listed_papers:
            old.is_active = False
    return exam


def add_exam(db: Session, code: str) -> Examination:
    """Add (or refresh) one examination with its subjects and patterns; nothing else in the database is touched."""
    order, ex = next((n, e) for n, e in enumerate(EXAMINATIONS) if e["code"] == code)
    wanted = {*ex["subjects"], *ex.get("general_subjects", [])}
    subjects = {row[0]: _seed_subject(db, n, *row) for n, row in enumerate(SUBJECTS) if row[0] in wanted}
    schemes = {s.code: s for s in db.scalars(select(MarkingScheme))}
    categories = {c.code: c for c in db.scalars(select(ExamCategory))}
    return _seed_exam(db, order, ex, categories, subjects, schemes)


def seed(db: Session) -> None:
    schemes = {
        s["code"]: _upsert(db, MarkingScheme, {"code": s["code"]}, {"name": s["name"], "rules": s["rules"]})
        for s in MARKING_SCHEMES
    }

    subjects = {row[0]: _seed_subject(db, order, *row) for order, row in enumerate(SUBJECTS)}
    _sync_topic_links(db, subjects)

    categories = {
        c["code"]: _upsert(db, ExamCategory, {"code": c["code"]}, {
            "name": c["name"], "description": c.get("description"), "display_order": order,
        })
        for order, c in enumerate(EXAM_CATEGORIES)
    }

    # Exams dropped from the seed data are hidden, not deleted: tests or
    # purchases may still point at them.
    seeded_codes = {ex["code"] for ex in EXAMINATIONS}
    for retired in db.scalars(select(Examination).where(Examination.code.not_in(seeded_codes),
                                                         Examination.is_active, Examination.admin_edited.is_(False))):
        retired.is_active = False
        print(f"Deactivated examination {retired.code}: no longer in the seed data.")

    for order, ex in enumerate(EXAMINATIONS):
        _seed_exam(db, order, ex, categories, subjects, schemes)


def main() -> None:
    from app.core.db import SessionLocal

    with SessionLocal() as db, db.begin():
        seed(db)
    print("Seed complete.")


if __name__ == "__main__":
    main()
