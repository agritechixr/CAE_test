"""Test series catalogue, purchases, coupons and access."""
import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models.enums import CouponKind, EntitlementSource, MockTestKind, OrderStatus


# ---------------- public / student ----------------

class SeriesTest(BaseModel):
    slug: str
    title: str
    kind: MockTestKind
    question_count: int
    duration_minutes: int
    is_free: bool
    available_from: datetime | None


class Access(BaseModel):
    valid_from: datetime
    valid_until: datetime
    active: bool
    source: EntitlementSource


class SeriesCard(BaseModel):
    slug: str
    title: str
    exam_code: str
    exam_name: str
    description: str | None
    price_paise: int
    validity_days: int
    is_free: bool
    test_count: int
    free_tests: int
    access: Access | None = None
    # Published tests by type: previous_year, full_length, chapter (topic and subject tests).
    contents: dict[str, int] = {}
    open_contents: dict[str, int] = {}  # the exam's tests open today, free ones included (as on Mock tests)
    coming: int = 0  # tests in the pack that open later
    # The launch offer, when it applies to this pack: its code and the price with it.
    offer_code: str | None = None
    offer_price_paise: int | None = None
    admin_view: bool = False  # the viewer is an admin: every test is open without buying


class EarlyOffer(BaseModel):
    total: int  # the first this many students get every paid pack free
    left: int


class LaunchOffer(BaseModel):
    code: str
    percent: int | None  # for a percentage coupon
    discount_paise: int | None  # for a flat one
    left: int | None  # uses left (None = no limit)
    total: int | None
    valid_until: datetime | None


class SeriesDetail(SeriesCard):
    tests: list[SeriesTest]
    payments_mode: str  # razorpay | upi | fake (development)
    upi_id: str | None = None  # upi mode only
    upi_name: str | None = None


class UpiClaimIn(BaseModel):
    utr: str = Field(pattern=r"^[0-9]{12}$")  # the 12-digit UPI reference number (UTR) from the payment app
    phone: str = Field(pattern=r"^[6-9][0-9]{9}$")
    amount_rupees: int = Field(ge=1, le=100000)


class UpiClaimOut(BaseModel):
    message: str


class QuoteIn(BaseModel):
    coupon_code: str | None = Field(default=None, max_length=40)


class Quote(BaseModel):
    list_price_paise: int
    discount_paise: int
    amount_paise: int
    coupon_code: str | None
    validity_days: int


class OrderIn(QuoteIn):
    idempotency_key: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class Checkout(BaseModel):
    order_id: uuid.UUID
    status: OrderStatus
    provider: str
    amount_paise: int
    currency: str
    razorpay_order_id: str | None
    key_id: str | None
    business_name: str
    description: str
    prefill: dict


class VerifyIn(BaseModel):
    razorpay_order_id: str = Field(max_length=64)
    razorpay_payment_id: str = Field(max_length=64)
    razorpay_signature: str = Field(max_length=128)


class OrderOut(BaseModel):
    order_id: uuid.UUID
    series_slug: str
    series_title: str
    status: OrderStatus
    list_price_paise: int
    discount_paise: int
    amount_paise: int
    coupon_code: str | None
    validity_days: int | None
    created_at: datetime
    paid_at: datetime | None
    payment_id: str | None
    failure_reason: str | None


class MyAccess(BaseModel):
    series_slug: str
    series_title: str
    exam_name: str
    valid_from: datetime
    valid_until: datetime
    active: bool
    source: EntitlementSource


# ---------------- admin ----------------

class SeriesItemIn(BaseModel):
    test_id: int
    available_from: datetime | None = None


class SeriesIn(BaseModel):
    title: str = Field(min_length=3, max_length=300)
    exam_code: str = Field(max_length=40)
    description: str | None = Field(default=None, max_length=5000)
    price_rupees: float = Field(ge=0, le=100000)
    validity_days: int = Field(ge=1, le=1095)
    is_free: bool = False
    is_active: bool = True
    items: list[SeriesItemIn] = Field(default_factory=list, max_length=300)

    @field_validator("exam_code")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.strip().upper()


class AdminSeriesItem(BaseModel):
    test_id: int
    title: str
    status: str
    kind: MockTestKind
    is_free: bool
    available_from: datetime | None


class AdminSeries(BaseModel):
    id: int
    slug: str
    title: str
    exam_code: str
    exam_name: str
    description: str | None
    price_paise: int
    validity_days: int
    is_free: bool
    is_active: bool
    items: list[AdminSeriesItem]
    students_with_access: int
    paid_orders: int
    revenue_paise: int
    warnings: list[str] = []


class CouponIn(BaseModel):
    code: str = Field(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    kind: CouponKind
    value: int = Field(gt=0, description="Percent (1-100) or rupees for a flat discount")
    max_discount_rupees: int | None = Field(default=None, ge=1)
    min_order_rupees: int | None = Field(default=None, ge=1)
    series_slug: str | None = None
    max_redemptions: int | None = Field(default=None, ge=1)
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    is_active: bool = True
    # Only this student (their email or mobile number) can use it; blank: anyone.
    student: str | None = Field(default=None, max_length=320)

    @field_validator("code")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.upper()


class CouponOut(BaseModel):
    id: int
    code: str
    kind: CouponKind
    value: int  # percent, or paise for flat
    max_discount_paise: int | None
    min_order_paise: int | None
    series_slug: str | None
    max_redemptions: int | None
    redemptions: int
    valid_from: datetime | None
    valid_until: datetime | None
    is_active: bool
    student: str | None = None  # the email (or mobile) of the only student who can use it


class AdminOrder(OrderOut):
    user_id: uuid.UUID
    user_name: str | None
    user_email: str | None
    provider: str
    razorpay_order_id: str | None


class SalesSummary(BaseModel):
    paid_orders: int
    revenue_paise: int
    refunded_orders: int
    pending_orders: int
    failed_orders: int
    active_students: int


class GrantIn(BaseModel):
    identifier: str = Field(max_length=320, description="Student's email or mobile number")
    series_slug: str
    days: int = Field(ge=1, le=1095)
    note: str | None = Field(default=None, max_length=300)


class RevokeIn(BaseModel):
    user_id: uuid.UUID
    series_slug: str
    note: str | None = Field(default=None, max_length=300)


class AccessRow(BaseModel):
    user_id: uuid.UUID
    user_name: str | None
    user_email: str | None
    series_slug: str
    series_title: str
    source: EntitlementSource
    valid_from: datetime
    valid_until: datetime
    active: bool
    note: str | None
