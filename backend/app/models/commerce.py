"""Test-series packages, coupons, orders, Razorpay payments and access.

Amounts are integers in paise to avoid rounding errors.
"""
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, int_pk, str_enum, uuid_pk
from app.models.enums import CouponKind, EntitlementSource, OrderStatus, PaymentStatus


class TestSeries(TimestampMixin, Base):
    __tablename__ = "test_series"
    __test__ = False  # keep pytest from trying to collect this class

    id: Mapped[int_pk]
    slug: Mapped[str] = mapped_column(String(160), unique=True)
    title: Mapped[str] = mapped_column(String(300))
    examination_id: Mapped[int] = mapped_column(ForeignKey("examinations.id"), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    price_paise: Mapped[int]
    validity_days: Mapped[int]
    is_free: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    items: Mapped[list["TestSeriesItem"]] = relationship(
        back_populates="series", cascade="all, delete-orphan", order_by="TestSeriesItem.position"
    )


class TestSeriesItem(Base):
    __tablename__ = "test_series_items"
    __test__ = False
    __table_args__ = (UniqueConstraint("series_id", "mock_test_id"),)

    id: Mapped[int_pk]
    series_id: Mapped[int] = mapped_column(ForeignKey("test_series.id", ondelete="CASCADE"))
    mock_test_id: Mapped[int] = mapped_column(ForeignKey("mock_tests.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(default=0)
    # Tests can be scheduled to unlock through the series.
    available_from: Mapped[datetime | None]

    series: Mapped[TestSeries] = relationship(back_populates="items")


class Coupon(TimestampMixin, Base):
    __tablename__ = "coupons"
    __table_args__ = (CheckConstraint("value > 0", name="positive_value"),)

    id: Mapped[int_pk]
    code: Mapped[str] = mapped_column(String(40), unique=True)  # stored upper-cased
    kind: Mapped[CouponKind] = mapped_column(str_enum(CouponKind, "coupon_kind"))
    value: Mapped[int]  # percent (1-100) or paise
    max_discount_paise: Mapped[int | None]
    min_order_paise: Mapped[int | None]
    series_id: Mapped[int | None] = mapped_column(ForeignKey("test_series.id"))  # NULL = any series
    max_redemptions: Mapped[int | None]
    redemptions: Mapped[int] = mapped_column(default=0)
    valid_from: Mapped[datetime | None]
    valid_until: Mapped[datetime | None]
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Set: only this student (CSV user id) can use the coupon, e.g. a special discount for one person.
    user_id: Mapped[uuid.UUID | None] = mapped_column(index=True)


class Order(TimestampMixin, Base):
    __tablename__ = "orders"

    id: Mapped[uuid_pk]
    user_id: Mapped[uuid.UUID] = mapped_column(index=True)  # CSV user id
    series_id: Mapped[int] = mapped_column(ForeignKey("test_series.id"))
    coupon_id: Mapped[int | None] = mapped_column(ForeignKey("coupons.id"))
    list_price_paise: Mapped[int]
    discount_paise: Mapped[int] = mapped_column(default=0)
    amount_paise: Mapped[int]
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    status: Mapped[OrderStatus] = mapped_column(str_enum(OrderStatus, "order_status"), default=OrderStatus.CREATED)
    razorpay_order_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    # Client-generated key so a double-clicked "Buy" creates only one order.
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True)
    paid_at: Mapped[datetime | None]
    # Copied when the order is made, so history stays right if the series changes later.
    series_title: Mapped[str | None] = mapped_column(String(300))
    validity_days: Mapped[int | None]
    provider: Mapped[str] = mapped_column(String(20), default="razorpay")  # razorpay | fake (development)
    failure_reason: Mapped[str | None] = mapped_column(String(300))


class Payment(TimestampMixin, Base):
    __tablename__ = "payments"

    id: Mapped[uuid_pk]
    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("orders.id"), index=True)
    razorpay_payment_id: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[PaymentStatus] = mapped_column(str_enum(PaymentStatus, "payment_status"))
    amount_paise: Mapped[int]
    method: Mapped[str | None] = mapped_column(String(40))
    signature_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_payload: Mapped[dict[str, Any] | None]


class PaymentWebhookEvent(Base):
    """Every Razorpay webhook, stored once (event id is unique) so retries are no-ops."""

    __tablename__ = "payment_webhook_events"

    id: Mapped[int_pk]
    provider_event_id: Mapped[str] = mapped_column(String(100), unique=True)
    event_type: Mapped[str] = mapped_column(String(100))
    payload: Mapped[dict[str, Any]]
    signature_valid: Mapped[bool]
    received_at: Mapped[datetime] = mapped_column(server_default=func.now())
    processed_at: Mapped[datetime | None]
    error: Mapped[str | None] = mapped_column(Text)


class Entitlement(TimestampMixin, Base):
    """A student's access to a test series for a period."""

    __tablename__ = "entitlements"
    __table_args__ = (UniqueConstraint("user_id", "series_id"),)

    id: Mapped[int_pk]
    user_id: Mapped[uuid.UUID] = mapped_column(index=True)  # CSV user id
    series_id: Mapped[int] = mapped_column(ForeignKey("test_series.id", ondelete="CASCADE"))
    source: Mapped[EntitlementSource] = mapped_column(str_enum(EntitlementSource, "entitlement_source"))
    last_order_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("orders.id"))
    valid_from: Mapped[datetime]
    valid_until: Mapped[datetime]
    note: Mapped[str | None] = mapped_column(String(300))  # why an admin granted or revoked it
