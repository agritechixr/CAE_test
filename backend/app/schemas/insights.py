from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class PublicReview(BaseModel):
    name: str
    exam_code: str | None
    rating: int
    text: str
    tests_taken: int
    created_at: datetime


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: str = Field(min_length=20, max_length=600)
    exam_code: str | None = Field(default=None, max_length=40)

    @field_validator("text")
    @classmethod
    def _clean(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 20:
            raise ValueError("Please write at least 20 characters.")
        return v


class MyReview(BaseModel):
    can_review: bool
    tests_taken: int
    review: "AdminReview | None" = None


class AdminReview(PublicReview):
    id: int
    status: str
    updated_at: datetime
    decided_at: datetime | None


class AdminReviewPage(BaseModel):
    items: list[AdminReview]
    counts: dict[str, int]


class ReviewDecision(BaseModel):
    status: str = Field(pattern="^(approved|rejected|pending)$")


class PushKey(BaseModel):
    key: str | None  # None: notifications are not set up on this server


class PushKeys(BaseModel):
    p256dh: str = Field(min_length=10, max_length=200)
    auth: str = Field(min_length=4, max_length=100)


class PushSubscribeIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=2000)
    keys: PushKeys

    @field_validator("endpoint")
    @classmethod
    def _https(cls, v: str) -> str:
        if not v.startswith("https://"):
            raise ValueError("Not a push service address.")
        return v


class PushUnsubscribeIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=2000)


class PushStatus(BaseModel):
    subscribed: bool
