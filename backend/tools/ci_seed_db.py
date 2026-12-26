"""For the CI smoke test only: create an empty SQLite database with the exams, papers and syllabus seeded.

    DATABASE_URL=sqlite:///ci.db python -m tools.ci_seed_db

Refuses any database that is not SQLite, so it can never touch the live PostgreSQL database.
"""
import os
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Base
from app.seed.run import seed

url = os.environ.get("DATABASE_URL", "")
if not url.startswith("sqlite:///"):
    sys.exit("ci_seed_db: DATABASE_URL must be a sqlite:/// file (never the live database)")
engine = create_engine(url)
Base.metadata.create_all(engine)
with Session(engine) as s:
    seed(s)
    s.commit()
print("seeded", url)
