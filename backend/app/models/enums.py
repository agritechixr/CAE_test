import enum


class UserRole(str, enum.Enum):
    STUDENT = "student"
    ADMIN = "admin"


class TokenPurpose(str, enum.Enum):
    EMAIL_VERIFICATION = "email_verification"
    PASSWORD_RESET = "password_reset"


class QuestionType(str, enum.Enum):
    MCQ = "MCQ"  # single correct option
    MSQ = "MSQ"  # one or more correct options
    NAT = "NAT"  # numerical answer type


class Difficulty(str, enum.Enum):
    EASY = "easy"
    MODERATE = "moderate"
    DIFFICULT = "difficult"


class QuestionStatus(str, enum.Enum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class QuestionSource(str, enum.Enum):
    ORIGINAL = "original"
    PREVIOUS_YEAR = "previous_year"
    AI_GENERATED = "ai_generated"  # practice question drafted by AI: always needs expert review


class DocumentKind(str, enum.Enum):
    PYQ_PAPER = "pyq_paper"  # previous-year question paper
    ANSWER_KEY = "answer_key"
    NOTES = "notes"  # study notes, textbooks, chapters
    OTHER = "other"


class MockTestKind(str, enum.Enum):
    FULL_LENGTH = "full_length"
    SUBJECT_WISE = "subject_wise"
    TOPIC_WISE = "topic_wise"
    PREVIOUS_YEAR = "previous_year"


class PublishStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class AttemptStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    AUTO_SUBMITTED = "auto_submitted"


class CouponKind(str, enum.Enum):
    PERCENT = "percent"
    FLAT = "flat"


class OrderStatus(str, enum.Enum):
    CREATED = "created"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentStatus(str, enum.Enum):
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    FAILED = "failed"
    REFUNDED = "refunded"


class EntitlementSource(str, enum.Enum):
    PURCHASE = "purchase"
    FREE = "free"
    ADMIN_GRANT = "admin_grant"


class ReportReason(str, enum.Enum):
    UNCLEAR = "unclear"              # the question is hard to understand
    WRONG_OPTIONS = "wrong_options"  # an option is wrong, missing or repeated
    WRONG_ANSWER = "wrong_answer"    # the marked correct answer is wrong
    OTHER = "other"


class ReportStatus(str, enum.Enum):
    OPEN = "open"
    FIXED = "fixed"        # the question was corrected
    REJECTED = "rejected"  # checked: the question is right as it is
