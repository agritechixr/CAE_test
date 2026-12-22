from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl

from app.schemas.notices import SourceHealth


class PublicPaper(BaseModel):
    id: int
    title: str
    authors: str
    venue: str | None
    year: int
    url: str
    topic: str
    summary: str | None
    featured: bool


class ResearchPage(BaseModel):
    topics: list[dict]  # [{"topic": ..., "count": n}] for the approved papers
    items: list[PublicPaper]


class AdminPaper(PublicPaper):
    source: str
    status: str
    published_on: date | None
    found_at: datetime


class AdminPaperPage(BaseModel):
    items: list[AdminPaper]
    total: int
    counts: dict[str, int]
    sources: list[SourceHealth]
    topics: list[str]


class PaperIn(BaseModel):
    title: str = Field(min_length=5, max_length=500)
    authors: str = Field(min_length=2, max_length=500)
    venue: str | None = Field(default=None, max_length=300)
    year: int = Field(ge=1900, le=2100)
    url: HttpUrl
    topic: str = Field(max_length=60)
    summary: str | None = Field(default=None, max_length=600)
    featured: bool = False


class PaperChange(BaseModel):
    status: Literal["pending", "approved", "hidden"] | None = None
    title: str | None = Field(default=None, min_length=5, max_length=500)
    topic: str | None = Field(default=None, max_length=60)
    summary: str | None = Field(default=None, max_length=600)
    featured: bool | None = None
