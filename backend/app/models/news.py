"""Agriculture news for the Current Affairs page: read once a day from a few websites, or added by an admin.

Nothing read from a website is shown until an admin approves it. Only the headline, a link and the admin's own
one-line summary are kept: never the article text (news articles are the publishers' copyright).
"""
from datetime import date, datetime

from sqlalchemy import String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, int_pk

NEWS_STATUSES = ("pending", "approved", "hidden")
NEWS_CATEGORIES = ("Schemes and policy", "Research and new varieties", "Institutions and events",
                   "Reports and data", "International", "Other")


class NewsItem(Base):
    __tablename__ = "news_items"
    __table_args__ = (UniqueConstraint("source", "url"),)

    id: Mapped[int_pk]
    source: Mapped[str] = mapped_column(String(40), index=True)  # a reader's code (icar, fao, dte) or "manual"
    title: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(1000))
    summary: Mapped[str | None] = mapped_column(Text)  # the admin's own words
    category: Mapped[str | None] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    news_date: Mapped[date] = mapped_column(index=True)  # the day it was found, unless the admin sets the real date
    found_at: Mapped[datetime] = mapped_column(server_default=func.now())
    decided_at: Mapped[datetime | None]
    decided_by: Mapped[str | None] = mapped_column(String(64))
