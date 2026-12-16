import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import ReportReason, ReportStatus


class ReportIn(BaseModel):
    reason: ReportReason
    comment: str | None = Field(None, max_length=1000)


class MyReport(BaseModel):
    question_id: int  # mock_test_question id, as in the paper and the result
    reason: ReportReason
    comment: str | None
    status: ReportStatus
    admin_reply: str | None
    created_at: datetime


class AdminReport(BaseModel):
    id: int
    question_public_id: uuid.UUID
    question_code: str
    question_stem: str
    test_title: str | None
    question_number: int | None
    reason: ReportReason
    comment: str | None
    status: ReportStatus
    admin_reply: str | None
    reporter_name: str | None
    created_at: datetime
    resolved_at: datetime | None
    reports_on_question: int  # all reports on this question, any status


class ReportPage(BaseModel):
    items: list[AdminReport]
    total: int
    counts: dict[str, int]  # by status


class ResolveIn(BaseModel):
    status: ReportStatus
    admin_reply: str | None = Field(None, max_length=1000)


class ResolveQuestionIn(BaseModel):
    status: ReportStatus = ReportStatus.FIXED
    admin_reply: str | None = Field(None, max_length=1000)


class ApplyOut(BaseModel):
    tests_updated: list[str]
    tests_skipped: list[str]  # type or number of options changed: fix those tests by hand
    attempts_remarked: int
    reports_closed: int = 0
