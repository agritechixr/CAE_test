"""Admin > Leaderboard: which students took tests in a period, how they did, and the details of each test.

Rank = average score in percent, counting only the first try of each test (a repeat has already seen the answers);
the same average: more tests first. Staff and test accounts are left out, as on the other owner pages.
"""
from datetime import datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.csv_store import UserRecord
from app.core.config import Settings
from app.models import Attempt, Examination, MockTest
from app.models.enums import AttemptStatus
from app.owner.stats import DONE, IST, day, iso, staff_ids, utc

# period -> (first day, last day) counted back from today; None: from the beginning
PERIODS = {"today": (0, 0), "yesterday": (1, 1), "week": (6, 0), "month": (29, 0), "all": (None, 0)}


def _pct(a: Attempt) -> float | None:
    return round(float(a.score) / float(a.max_score) * 100, 1) if a.score is not None and a.max_score else None


def leaderboard(db: Session, users: list[UserRecord], settings: Settings, period: str, now: datetime) -> dict:
    back, until = PERIODS[period]
    today = day(now)
    start = None if back is None else datetime.combine(today - timedelta(days=back), time(), IST)
    end = datetime.combine(today - timedelta(days=until - 1), time(), IST)
    staff = staff_ids(users, settings)
    people = {u.id: u for u in users if u.id not in staff}

    query = (select(Attempt, MockTest.title, MockTest.kind, Examination.short_name)
             .join(MockTest, MockTest.id == Attempt.mock_test_id)
             .join(Examination, Examination.id == MockTest.examination_id))
    by: dict[str, list[tuple[datetime, dict, bool]]] = {}
    for a, title, kind, exam in db.execute(query):
        done = a.status in DONE
        at = utc(a.submitted_at if done and a.submitted_at else a.started_at)  # a test counts on the day it was finished
        if str(a.user_id) not in people or at >= end or (start and at < start):
            continue
        seconds = (at - utc(a.started_at)).total_seconds() - (a.paused_seconds or 0) if done else None
        by.setdefault(str(a.user_id), []).append((at, {
            "id": str(a.id), "test": title, "exam": exam, "kind": kind.value, "at": iso(at), "finished": done,
            "time_ran_out": a.status == AttemptStatus.AUTO_SUBMITTED, "try": a.attempt_number,
            "score": float(a.score) if done and a.score is not None else None,
            "max_score": float(a.max_score) if done and a.max_score is not None else None, "pct": _pct(a) if done else None,
            "correct": a.correct_count, "wrong": a.incorrect_count, "blank": a.unanswered_count,
            "minutes": max(1, round(seconds / 60)) if seconds is not None else None,
        }, done))

    rows = []
    for uid, items in by.items():
        items.sort(key=lambda x: x[0], reverse=True)
        tests = [t for _, t, _ in items]
        finished = [t for t in tests if t["finished"]]
        first = [t["pct"] for t in finished if t["try"] == 1 and t["pct"] is not None]
        rows.append({
            "user_id": uid, "name": people[uid].name, "finished": len(finished), "open": len(tests) - len(finished),
            "average": round(sum(first) / len(first), 1) if first else None, "best": max(first) if first else None,
            "correct": sum(t["correct"] or 0 for t in finished), "wrong": sum(t["wrong"] or 0 for t in finished),
            "minutes": sum(t["minutes"] or 0 for t in finished), "last": tests[0]["at"], "tests": tests, "rank": None,
        })
    # Ranked students first; then those with only repeats or tests they have not finished.
    rows.sort(key=lambda r: (r["average"] is None, -(r["average"] or 0), -r["finished"], r["name"].lower()))
    for i, r in enumerate(rows, 1):
        r["rank"] = i if r["average"] is not None else None
    averages = [r["average"] for r in rows if r["average"] is not None]
    return {"period": period, "students": len(rows), "finished": sum(r["finished"] for r in rows),
            "open": sum(r["open"] for r in rows),
            "average": round(sum(averages) / len(averages), 1) if averages else None, "rows": rows}
