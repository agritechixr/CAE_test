"""Test series: prices, coupons, orders, payment confirmation, webhooks and access.

Safety rules:
  * Access is granted only after the payment is confirmed by Razorpay (signature AND the
    payment fetched from Razorpay with the right order, amount and status), or by a webhook
    with a valid signature.
  * Granting is idempotent: the same payment confirmed by the browser and the webhook, or
    twice, gives access once. A double-clicked Buy makes one order (idempotency key).
  * Buying again while access is valid extends it from its current end date.
"""
import hashlib
import uuid
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.commerce.gateway import GatewayError
from app.core import clock
from app.models import (
    Coupon, Entitlement, MockTest, Order, Payment, PaymentWebhookEvent, TestSeries, TestSeriesItem,
)
from app.models.enums import CouponKind, EntitlementSource, OrderStatus, PaymentStatus, PublishStatus


def bad(message: str, status: int = 422) -> HTTPException:
    return HTTPException(status, detail=message)


def rupees(paise: int) -> str:
    return f"₹{paise // 100:,}" + (f".{paise % 100:02d}" if paise % 100 else "")


# ---------------- access ----------------

def active_entitlement(db: Session, user_id: str, series_id: int) -> Entitlement | None:
    e = db.scalar(select(Entitlement).where(Entitlement.user_id == uuid.UUID(user_id),
                                            Entitlement.series_id == series_id))
    if e and clock.aware(e.valid_from) <= clock.now() < clock.aware(e.valid_until):
        return e
    return None


def accessible_test_ids(db: Session, user_id: str) -> set[int]:
    """Tests unlocked for this student through a valid series purchase/enrolment.

    A pack taken off sale stops unlocking purchases, but access an admin gave by hand (e.g. to a tester, for a
    pack not yet on sale) keeps working until it expires or is revoked."""
    now = clock.now()
    rows = db.execute(
        select(TestSeriesItem.mock_test_id, TestSeriesItem.available_from)
        .join(TestSeries, TestSeries.id == TestSeriesItem.series_id)
        .join(Entitlement, Entitlement.series_id == TestSeries.id)
        .where(Entitlement.user_id == uuid.UUID(user_id),
               or_(TestSeries.is_active, Entitlement.source == EntitlementSource.ADMIN_GRANT),
               Entitlement.valid_from <= now, Entitlement.valid_until > now)).all()
    return {tid for tid, available in rows if available is None or clock.aware(available) <= now}


def can_take(db: Session, test: MockTest, user_id: str) -> bool:
    from app.mocktests import daily  # today's free GATE AG mock (10:00 to midnight)
    return test.is_free or test.id in accessible_test_ids(db, user_id) or daily.open_now(db, test)


def series_offering(db: Session, test_ids: list[int]) -> dict[int, list[TestSeries]]:
    """Active series that include each test (to show "unlock with ...")."""
    out: dict[int, list[TestSeries]] = {}
    if not test_ids:
        return out
    rows = db.execute(select(TestSeriesItem.mock_test_id, TestSeries)
                      .join(TestSeries, TestSeries.id == TestSeriesItem.series_id)
                      .where(TestSeriesItem.mock_test_id.in_(test_ids), TestSeries.is_active)).all()
    for tid, series in rows:
        out.setdefault(tid, []).append(series)
    return out


def grant(db: Session, user_id: str, series: TestSeries, days: int, source: EntitlementSource,
          order: Order | None = None, note: str | None = None) -> Entitlement:
    now = clock.now()
    e = db.scalar(select(Entitlement).where(Entitlement.user_id == uuid.UUID(user_id),
                                            Entitlement.series_id == series.id))
    if e is None:
        e = Entitlement(user_id=uuid.UUID(user_id), series_id=series.id, source=source, valid_from=now,
                        valid_until=now + timedelta(days=days))
        db.add(e)
    else:
        current_end = clock.aware(e.valid_until)
        if current_end > now and clock.aware(e.valid_from) <= now:
            e.valid_until = current_end + timedelta(days=days)  # renewal: extend
        else:
            e.valid_from, e.valid_until = now, now + timedelta(days=days)
        e.source = source
    e.last_order_id = order.id if order else e.last_order_id
    e.note = note
    db.flush()
    return e


def revoke(db: Session, user_id: str, series_id: int, note: str | None = None) -> Entitlement | None:
    e = db.scalar(select(Entitlement).where(Entitlement.user_id == uuid.UUID(user_id),
                                            Entitlement.series_id == series_id))
    if e is not None:
        e.valid_until = min(clock.aware(e.valid_until), clock.now())
        e.note = note
    return e


# ---------------- prices and coupons ----------------

def get_series(db: Session, slug: str, *, active_only: bool = True) -> TestSeries:
    s = db.scalar(select(TestSeries).where(TestSeries.slug == slug))
    if s is None or (active_only and not s.is_active):
        raise bad("Test series not found.", 404)
    return s


def check_coupon(db: Session, code: str, series: TestSeries, user_id: str | None) -> Coupon:
    coupon = db.scalar(select(Coupon).where(Coupon.code == code.strip().upper()))
    now = clock.now()
    if coupon is None or not coupon.is_active:
        raise bad("This coupon code is not valid.")
    if coupon.valid_from and clock.aware(coupon.valid_from) > now:
        raise bad("This coupon is not active yet.")
    if coupon.valid_until and clock.aware(coupon.valid_until) <= now:
        raise bad("This coupon has expired.")
    if coupon.user_id and (not user_id or uuid.UUID(user_id) != coupon.user_id):
        raise bad("This coupon is not for your account. Log in with the account it was given to.")
    if coupon.series_id and coupon.series_id != series.id:
        raise bad("This coupon is for a different test series.")
    if coupon.min_order_paise and series.price_paise < coupon.min_order_paise:
        raise bad(f"This coupon needs an order of at least {rupees(coupon.min_order_paise)}.")
    if coupon.max_redemptions is not None and coupon.redemptions >= coupon.max_redemptions:
        raise bad("This coupon has been fully used.")
    if user_id and db.scalar(select(func.count()).select_from(Order).where(
            Order.user_id == uuid.UUID(user_id), Order.coupon_id == coupon.id, Order.status == OrderStatus.PAID)):
        raise bad("You have already used this coupon.")
    return coupon


def launch_offer(db: Session, code: str) -> Coupon | None:
    """The launch-offer coupon while anyone can still use it (active, in its dates, uses left)."""
    if not code:
        return None
    coupon = db.scalar(select(Coupon).where(Coupon.code == code.strip().upper()))
    now = clock.now()
    if coupon is None or not coupon.is_active:
        return None
    if (coupon.valid_from and clock.aware(coupon.valid_from) > now) or (
            coupon.valid_until and clock.aware(coupon.valid_until) <= now):
        return None
    if coupon.max_redemptions is not None and coupon.redemptions >= coupon.max_redemptions:
        return None
    return coupon


def offer_discount(coupon: Coupon, series: TestSeries) -> int:
    """What the coupon takes off this pack's price (0 if it does not apply to it)."""
    if series.is_free or not series.price_paise or (coupon.series_id and coupon.series_id != series.id):
        return 0
    if coupon.min_order_paise and series.price_paise < coupon.min_order_paise:
        return 0
    discount = series.price_paise * coupon.value // 100 if coupon.kind == CouponKind.PERCENT else coupon.value
    if coupon.max_discount_paise is not None:
        discount = min(discount, coupon.max_discount_paise)
    return min(discount, series.price_paise)


def price(db: Session, series: TestSeries, coupon_code: str | None, user_id: str | None) -> tuple[int, int, Coupon | None]:
    """(list price, discount, coupon), all in paise."""
    if not coupon_code or not coupon_code.strip():
        return series.price_paise, 0, None
    coupon = check_coupon(db, coupon_code, series, user_id)
    if coupon.kind == CouponKind.PERCENT:
        discount = series.price_paise * coupon.value // 100
    else:
        discount = coupon.value
    if coupon.max_discount_paise is not None:
        discount = min(discount, coupon.max_discount_paise)
    return series.price_paise, min(discount, series.price_paise), coupon


# ---------------- orders ----------------

MIN_PAYMENT_PAISE = 100  # Razorpay's minimum is ₹1


def create_order(db: Session, user_id: str, series: TestSeries, coupon_code: str | None, idempotency_key: str,
                 gateway) -> Order:
    existing = db.scalar(select(Order).where(Order.idempotency_key == idempotency_key))
    if existing is not None:
        if str(existing.user_id) != user_id:
            raise bad("Please reload the page and try again.", 409)
        return existing  # double click / retry: same order
    if series.is_free or series.price_paise == 0:
        raise bad("This series is free: enrol instead.")
    listed, discount, coupon = price(db, series, coupon_code, user_id)
    amount = listed - discount
    if 0 < amount < MIN_PAYMENT_PAISE:
        raise bad("The amount after the coupon is below ₹1, which cannot be paid online.")
    order = Order(id=uuid.uuid4(), user_id=uuid.UUID(user_id), series_id=series.id,
                  coupon_id=coupon.id if coupon else None, list_price_paise=listed, discount_paise=discount,
                  amount_paise=amount, status=OrderStatus.CREATED, idempotency_key=idempotency_key,
                  series_title=series.title, validity_days=series.validity_days,
                  provider="coupon" if amount == 0 else gateway.name)
    db.add(order)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return db.scalar(select(Order).where(Order.idempotency_key == idempotency_key))
    if amount == 0:  # a 100% coupon: nothing to pay
        _mark_paid(db, order, payment_id=None, amount=0, method="coupon", raw=None)
        return order
    try:
        order.razorpay_order_id = gateway.create_order(amount, str(order.id), {
            "order_id": str(order.id), "series": series.slug})
    except GatewayError as exc:
        order.status = OrderStatus.FAILED
        order.failure_reason = str(exc)[:300]
        db.commit()
        raise bad(str(exc), 502) from exc
    db.flush()
    return order


def _mark_paid(db: Session, order: Order, *, payment_id: str | None, amount: int, method: str | None,
               raw: dict | None, verified: bool = True) -> bool:
    """Record the payment and grant access. Returns False if it was already done."""
    if order.status == OrderStatus.PAID:
        return False
    if amount != order.amount_paise:
        raise bad("The payment amount does not match the order.", 409)
    if payment_id:
        if db.scalar(select(Payment).where(Payment.razorpay_payment_id == payment_id)) is None:
            db.add(Payment(order_id=order.id, razorpay_payment_id=payment_id, status=PaymentStatus.CAPTURED,
                           amount_paise=amount, method=method, signature_verified=verified, raw_payload=raw))
    order.status = OrderStatus.PAID
    order.paid_at = clock.now()
    order.failure_reason = None
    if order.coupon_id:
        coupon = db.get(Coupon, order.coupon_id)
        coupon.redemptions += 1
    series = db.get(TestSeries, order.series_id)
    grant(db, str(order.user_id), series, order.validity_days or series.validity_days, EntitlementSource.PURCHASE,
          order)
    db.flush()
    return True


def _confirm_with_gateway(db: Session, order: Order, payment_id: str, gateway) -> bool:
    """Fetch the payment from Razorpay; capture if only authorised; then mark the order paid."""
    try:
        payment = gateway.fetch_payment(payment_id)
        if payment.get("order_id") != order.razorpay_order_id:
            raise bad("This payment belongs to a different order.", 409)
        if payment.get("status") == "authorized":
            payment = gateway.capture(payment_id, order.amount_paise)
    except GatewayError as exc:
        raise bad(str(exc), 502) from exc
    if payment.get("status") != "captured":
        raise bad("The payment is not complete yet. If money was taken, access is given automatically "
                  "within a few minutes.", 409)
    return _mark_paid(db, order, payment_id=payment_id, amount=int(payment.get("amount", -1)),
                      method=payment.get("method"), raw=payment)


def verify_checkout(db: Session, order: Order, razorpay_order_id: str, payment_id: str, signature: str,
                    gateway) -> Order:
    if order.status == OrderStatus.PAID:
        return order
    if razorpay_order_id != order.razorpay_order_id:
        raise bad("This payment belongs to a different order.", 409)
    if not gateway.checkout_signature_ok(razorpay_order_id, payment_id, signature):
        raise bad("The payment could not be verified.", 400)
    _confirm_with_gateway(db, order, payment_id, gateway)
    return order


def get_order(db: Session, order_id: uuid.UUID, user_id: str, *, lock: bool = False) -> Order:
    query = select(Order).where(Order.id == order_id)
    if lock:
        query = query.with_for_update()
    order = db.scalar(query)
    if order is None or str(order.user_id) != user_id:
        raise bad("Order not found.", 404)
    return order


# ---------------- webhooks ----------------

def handle_webhook(db: Session, body: bytes, signature: str, event_id: str | None, payload: dict, gateway) -> str:
    """Store every event once; act only on events with a valid signature."""
    event_key = event_id or "sha256:" + hashlib.sha256(body).hexdigest()
    if db.scalar(select(PaymentWebhookEvent).where(PaymentWebhookEvent.provider_event_id == event_key)):
        return "duplicate"
    valid = gateway.webhook_signature_ok(body, signature)
    event = PaymentWebhookEvent(provider_event_id=event_key, event_type=str(payload.get("event", ""))[:100],
                                payload=payload, signature_valid=valid)
    db.add(event)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return "duplicate"
    if not valid:
        event.error = "invalid signature"
        db.commit()
        return "invalid"

    kind = payload.get("event", "")
    entity = (payload.get("payload", {}).get("payment") or {}).get("entity") or {}
    try:
        order = db.scalar(select(Order).where(Order.razorpay_order_id == entity.get("order_id")).with_for_update()) \
            if entity.get("order_id") else None
        if kind in ("payment.captured", "order.paid") and order is not None:
            _mark_paid(db, order, payment_id=entity.get("id"), amount=int(entity.get("amount", -1)),
                       method=entity.get("method"), raw=entity)
        elif kind == "payment.failed" and order is not None and order.status == OrderStatus.CREATED:
            order.status = OrderStatus.FAILED
            order.failure_reason = (entity.get("error_description") or "Payment failed")[:300]
        elif kind in ("refund.processed", "payment.refunded") and order is not None:
            order.status = OrderStatus.REFUNDED
            payment = db.scalar(select(Payment).where(Payment.razorpay_payment_id == entity.get("id")))
            if payment:
                payment.status = PaymentStatus.REFUNDED
            e = db.scalar(select(Entitlement).where(Entitlement.user_id == order.user_id,
                                                    Entitlement.series_id == order.series_id))
            if e is not None and e.last_order_id == order.id:
                revoke(db, str(order.user_id), order.series_id, "Refunded")
        event.processed_at = clock.now()
    except HTTPException as exc:
        event.error = str(exc.detail)[:500]
    db.commit()
    return "processed"


# ---------------- helpers for listings ----------------

def published_items(db: Session, series: TestSeries) -> list[tuple[TestSeriesItem, MockTest]]:
    rows = db.execute(select(TestSeriesItem, MockTest).join(MockTest, MockTest.id == TestSeriesItem.mock_test_id)
                      .where(TestSeriesItem.series_id == series.id, MockTest.status == PublishStatus.PUBLISHED)
                      .order_by(TestSeriesItem.position)).all()
    return list(rows)


def expires_soon(e: Entitlement | None, days: int = 7) -> bool:
    return bool(e and clock.aware(e.valid_until) - clock.now() < timedelta(days=days))


def as_dt(value: datetime | None) -> datetime | None:
    return clock.aware(value)
