"""Research papers on agriculture (machinery, computer vision, vision-language models, satellites, irrigation, soil
and water conservation) for the "Research and development" section.

Papers come from a curated list or from a daily arXiv search; arXiv ones wait for an admin's approval. We keep the
citation (title, authors, venue, year), a link and our own one- or two-line note on why the paper matters, never
the abstract or the paper's text.
"""
from datetime import date, datetime

from sqlalchemy import String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, int_pk

PAPER_STATUSES = ("pending", "approved", "hidden")
PAPER_TOPICS = ("Farm machinery and robotics", "Computer vision", "Vision-language and AI models",
                "Satellite and remote sensing", "Irrigation and water management", "Soil and water conservation",
                "Reviews and surveys", "Other")


class ResearchPaper(Base):
    __tablename__ = "research_papers"

    id: Mapped[int_pk]
    source: Mapped[str] = mapped_column(String(40), index=True)  # curated, arxiv or manual
    title: Mapped[str] = mapped_column(String(500))
    authors: Mapped[str] = mapped_column(String(500))  # "A. Author, B. Author et al."
    venue: Mapped[str | None] = mapped_column(String(300))  # journal / conference / "arXiv preprint"
    year: Mapped[int]
    url: Mapped[str] = mapped_column(String(1000), unique=True)
    topic: Mapped[str] = mapped_column(String(60), index=True)
    summary: Mapped[str | None] = mapped_column(Text)  # our own words: why it matters
    featured: Mapped[bool] = mapped_column(default=False)  # shown on the home page
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    published_on: Mapped[date | None]
    found_at: Mapped[datetime] = mapped_column(server_default=func.now())
    decided_at: Mapped[datetime | None]
    decided_by: Mapped[str | None] = mapped_column(String(64))
