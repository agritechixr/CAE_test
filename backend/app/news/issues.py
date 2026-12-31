"""The current-affairs magazine: a daily, weekly and monthly issue, made by themselves from the approved news.

Nothing is stored: an issue is the approved news of its days, so a corrected or hidden item changes in every issue.
  * daily: every day that has approved news;
  * weekly: Monday to Sunday, out on the Monday after;
  * monthly: a calendar month, out on the 1st of the next month.
A weekly or monthly issue with fewer than SMALLEST items is not made.
"""
from collections import Counter
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import NewsItem

KINDS = ("daily", "weekly", "monthly")
SHOWN = {"daily": 14, "weekly": 8, "monthly": 12}  # how many past issues are offered
SMALLEST = 5


def span(kind: str, day: date) -> tuple[date, date]:
    """The first and last day of the issue that `day` belongs to."""
    if kind == "daily":
        return day, day
    if kind == "weekly":
        first = day - timedelta(days=day.weekday())
        return first, first + timedelta(days=6)
    first = day.replace(day=1)
    return first, (first + timedelta(days=31)).replace(day=1) - timedelta(days=1)


def issues(db: Session, today: date) -> dict[str, list[tuple[date, date, int]]]:
    """(first day, last day, number of items) of the issues that are out, newest first."""
    per_day = db.execute(select(NewsItem.news_date, func.count()).where(
        NewsItem.status == "approved", NewsItem.news_date <= today).group_by(NewsItem.news_date)).all()
    out = {}
    for kind in KINDS:
        count: Counter = Counter()
        for day, n in per_day:
            count[span(kind, day)] += n
        ready = [(a, b, n) for (a, b), n in count.items() if kind == "daily" or (b < today and n >= SMALLEST)]
        out[kind] = sorted(ready, reverse=True)[:SHOWN[kind]]
    return out


def items(db: Session, first: date, last: date) -> list[NewsItem]:
    return list(db.scalars(select(NewsItem).where(NewsItem.status == "approved", NewsItem.news_date.between(first, last))
                           .order_by(NewsItem.news_date.desc(), NewsItem.id.desc())))
