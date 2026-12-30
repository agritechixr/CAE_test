from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class PublicNotice(BaseModel):
    id: int
    title: str
    url: str
    exam_code: str | None
    source: str
    published_on: date | None


class AdminNotice(PublicNotice):
    status: str
    relevant: bool
    show_until: date | None
    found_at: datetime
    decided_at: datetime | None
    telegram_at: datetime | None = None  # when it was sent to the Telegram channel and groups


class SharedNotice(BaseModel):
    notice: AdminNotice
    sent: int  # chats that got it, of `chats`
    chats: int


class SourceHealth(BaseModel):
    code: str
    name: str
    group: str = ""
    url: str
    last_run_at: datetime | None
    last_ok_at: datetime | None
    last_found: int
    last_new: int
    last_error: str | None
    warning: str | None  # why the admin should look at this source


class NoticePage(BaseModel):
    items: list[AdminNotice]
    total: int
    counts: dict[str, int]
    sources: list[SourceHealth]
    telegram: bool = False  # the bot is set up: show the Share on Telegram button
    by_hand: list[dict[str, str]] = []  # websites that cannot be read: to open now and then


class NoticeIn(BaseModel):
    title: str = Field(min_length=5, max_length=500)
    url: HttpUrl
    exam_code: str | None = Field(default=None, max_length=40)
    published_on: date | None = None
    show_until: date | None = None


class NoticeChange(BaseModel):
    status: Literal["pending", "approved", "hidden"] | None = None
    title: str | None = Field(default=None, min_length=5, max_length=500)
    exam_code: str | None = Field(default=None, max_length=40)
    published_on: date | None = None
    show_until: date | None = None
