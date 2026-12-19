"""Exam notifications from official websites (read once a day) or added by an admin.

Nothing read from a website is shown until an admin approves it (status pending -> approved, or hidden).
"""
from datetime import date, datetime

from sqlalchemy import String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, int_pk

NOTICE_STATUSES = ("pending", "approved", "hidden")


class ExamNotice(Base):
    __tablename__ = "exam_notices"
    __table_args__ = (UniqueConstraint("source", "url"),)

    id: Mapped[int_pk]
    source: Mapped[str] = mapped_column(String(40), index=True)  # a reader's code (bpsc, gate) or "manual"
    exam_code: Mapped[str | None] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(1000))  # the official page or PDF
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    relevant: Mapped[bool] = mapped_column(default=False)  # mentions agriculture (or the source is all relevant)
    published_on: Mapped[date | None]  # the notice's date, when it can be read from it
    show_until: Mapped[date | None]  # hidden from the home page after this day
    found_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
    decided_at: Mapped[datetime | None]
    decided_by: Mapped[str | None] = mapped_column(String(64))


class NoticeSource(Base):
    """How the last daily read of each official website went: the admin page warns when one stops working."""
    __tablename__ = "notice_sources"

    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    last_run_at: Mapped[datetime | None]
    last_ok_at: Mapped[datetime | None]
    last_found: Mapped[int] = mapped_column(default=0)  # notice links read on the page
    last_new: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[str | None] = mapped_column(Text)
