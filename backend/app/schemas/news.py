from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl

from app.schemas.notices import SourceHealth


class PublicNews(BaseModel):
    id: int
    title: str
    url: str
    summary: str | None
    category: str | None
    source: str
    source_name: str
    news_date: date


class NewsMonth(BaseModel):
    month: str  # 2026-12
    count: int


class NewsMonthPage(BaseModel):
    month: str | None
    months: list[NewsMonth]
    items: list[PublicNews]


class NewsIssue(BaseModel):
    first: date  # also the issue's address: /current-affairs/weekly/2026-12-21
    last: date
    count: int


class NewsIssues(BaseModel):
    daily: list[NewsIssue]
    weekly: list[NewsIssue]
    monthly: list[NewsIssue]


class NewsIssuePage(NewsIssue):
    kind: str
    items: list[PublicNews]
    others: list[NewsIssue]  # the other issues of this kind, newest first


class AdminNews(PublicNews):
    status: str
    found_at: datetime
    decided_at: datetime | None


class AdminNewsPage(BaseModel):
    items: list[AdminNews]
    total: int
    counts: dict[str, int]
    sources: list[SourceHealth]
    categories: list[str]


class NewsIn(BaseModel):
    title: str = Field(min_length=5, max_length=500)
    url: HttpUrl
    summary: str | None = Field(default=None, max_length=600)
    category: str | None = Field(default=None, max_length=60)
    news_date: date | None = None


class NewsChange(BaseModel):
    status: Literal["pending", "approved", "hidden"] | None = None
    title: str | None = Field(default=None, min_length=5, max_length=500)
    summary: str | None = Field(default=None, max_length=600)
    category: str | None = Field(default=None, max_length=60)
    news_date: date | None = None
