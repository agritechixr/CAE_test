"""Import every model so Base.metadata is complete (Alembic relies on this)."""
from app.models.attempts import Attempt, AttemptResponse
from app.models.audit import AuditLog
from app.models.base import Base
from app.models.documents import Document
from app.models.catalog import ExamCategory, Examination, ExaminationSubject, ExamPattern, MarkingScheme, Subject, SyllabusDocument, Topic, TopicLink
from app.models.contact import ContactMessage
from app.models.email_prefs import EmailPref
from app.models.notices import ExamNotice, NoticeSource
from app.models.news import NewsItem
from app.models.research import ResearchPaper
from app.models.commerce import (
    Coupon,
    Entitlement,
    Order,
    Payment,
    PaymentWebhookEvent,
    TestSeries,
    TestSeriesItem,
)
from app.models.mock_tests import MockTest, MockTestQuestion, MockTestSection
from app.models.reports import QuestionReport
from app.models.saved import SavedQuestion
from app.models.insights import PushMessage, PushSubscription, QuestionStat, Review
from app.models.questions import Question, QuestionExamination, QuestionMedia, QuestionOption, QuestionRevision
from app.models.visits import PageView
from app.models.users import AuthToken, User, UserExamination

__all__ = [n for n in dir() if not n.startswith("_")]
