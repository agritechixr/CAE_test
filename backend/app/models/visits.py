"""Page views, for the owner's visitor statistics.

No IP address or full browser string is kept: a random visitor id from the browser (localStorage), the page,
where the visitor came from (site name only), phone/tablet/desktop, the country Cloudflare reports, and the
account when someone is logged in.
"""
import uuid
from datetime import datetime

from sqlalchemy import Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, int_pk


class PageView(Base):
    __tablename__ = "page_views"
    __table_args__ = (Index("ix_page_views_created_at", "created_at"),)

    id: Mapped[int_pk]
    visitor_id: Mapped[str] = mapped_column(String(40), index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(index=True)  # CSV user id when logged in
    path: Mapped[str] = mapped_column(String(300))
    referrer: Mapped[str | None] = mapped_column(String(120))  # site name only, e.g. google.com
    utm_source: Mapped[str | None] = mapped_column(String(80))
    device: Mapped[str] = mapped_column(String(10), default="desktop")  # phone | tablet | desktop
    country: Mapped[str | None] = mapped_column(String(2))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
