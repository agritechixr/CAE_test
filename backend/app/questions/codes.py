"""Readable question IDs: AG-<subject>-0001, numbered per subject prefix."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Question

CODE_PATTERN = r"^[A-Z0-9][A-Z0-9-]{2,39}$"


def prefix_for(subject_code: str) -> str:
    """FARM_MACHINERY -> AG-FARMMACH, SWCE -> AG-SWCE (at most 8 characters from the subject code)."""
    return "AG-" + re.sub(r"[^A-Z0-9]", "", subject_code.upper())[:8]


def next_code(db: Session, subject_code: str) -> str:
    prefix = prefix_for(subject_code)
    taken = db.scalars(select(Question.code).where(Question.code.like(f"{prefix}-%"))).all()
    numbers = [int(m.group(1)) for c in taken if (m := re.fullmatch(rf"{re.escape(prefix)}-(\d+)", c))]
    return f"{prefix}-{max(numbers, default=0) + 1:04d}"
