from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.auth.validation import normalize_email, normalize_name, normalize_phone


class ContactIn(BaseModel):
    name: str = Field(max_length=200)
    phone: str = Field(max_length=20)
    email: str = Field(max_length=320)
    message: str = Field(max_length=4000)
    page: str | None = Field(default=None, max_length=200)
    website: str = Field(default="", max_length=200)  # hidden from people: bots that fill it are ignored

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        return normalize_name(v)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        return normalize_email(v)

    @field_validator("message")
    @classmethod
    def _message(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5:
            raise ValueError("Please write your message (at least 5 characters).")
        return v


class ContactOut(BaseModel):
    message: str


class AdminContactMessage(BaseModel):
    id: int
    name: str
    phone: str
    email: str
    message: str
    page: str | None
    handled: bool
    created_at: datetime


class ContactPage(BaseModel):
    items: list[AdminContactMessage]
    total: int
    open: int


class HandledIn(BaseModel):
    handled: bool
