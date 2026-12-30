"""Test-series catalogue (public), purchases and access (students), Razorpay webhook."""
import json
import uuid

from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import UserRecord
from app.auth.deps import get_audit_log, get_current_user, get_optional_user, opens_every_test
from app.commerce import gateway as gateways
from app.commerce import early, service
from app.core import clock
from app.contact import notice, send_notice
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.models import ContactMessage, Coupon, Entitlement, Examination, MockTest, Order, Payment, TestSeries
from app.models.enums import CouponKind, EntitlementSource, OrderStatus, PublishStatus
from app.mocktests import engine
from app.schemas.commerce import (
    EarlyOffer, LaunchOffer,
    Access, Checkout, MyAccess, OrderIn, OrderOut, Quote, QuoteIn, SeriesCard, SeriesDetail, SeriesTest, UpiClaimIn, UpiClaimOut, VerifyIn,
)

router = APIRouter(tags=["test series and payments"])
EXTEND_DAYS = 30  # an active pack can be paid for again only in its last days (same limit on the pack page)


def get_gateway(settings: Settings = Depends(get_settings)):
    try:
        return gateways.from_settings(settings)
    except gateways.GatewayError as exc:
        raise HTTPException(503, detail=str(exc)) from exc


def _access(db: Session, user: UserRecord | None, series: TestSeries) -> Access | None:
    if user is None:
        return None
    e = db.scalar(select(Entitlement).where(Entitlement.user_id == uuid.UUID(user.id),
                                            Entitlement.series_id == series.id))
    if e is None:
        return None
    now = clock.now()
    return Access(valid_from=clock.aware(e.valid_from), valid_until=clock.aware(e.valid_until), source=e.source,
                  active=clock.aware(e.valid_from) <= now < clock.aware(e.valid_until))


def _contents(items) -> dict[str, int]:
    out = {"previous_year": 0, "full_length": 0, "chapter": 0}
    for _, t in items:
        kind = getattr(t.kind, "value", str(t.kind))
        key = "chapter" if kind in ("topic_wise", "subject_wise") else kind
        out[key] = out.get(key, 0) + 1
    return out


def _open_tests(db: Session, exam: Examination) -> dict[str, int]:
    """Every test of the exam a student can open today, free ones included: the counts the Mock tests page shows."""
    tests = db.scalars(select(MockTest).where(MockTest.examination_id == exam.id,
                                              MockTest.status == PublishStatus.PUBLISHED,
                                              MockTest.demo_of_id.is_(None)))
    return _contents([(None, t) for t in tests if engine.is_open(t)])


def _coming(items) -> int:
    """Tests in the pack that open later (released week by week)."""
    now = clock.now()
    return sum(1 for item, t in items if not engine.is_open(t)
               or (item.available_from is not None and clock.aware(item.available_from) > now))


def _card(db: Session, series: TestSeries, exam: Examination, user: UserRecord | None, cls=SeriesCard, **extra):
    items = service.published_items(db, series)
    offer = service.launch_offer(db, get_settings().launch_offer_code)
    off = service.offer_discount(offer, series) if offer else 0
    return cls(slug=series.slug, title=series.title, exam_code=exam.code, exam_name=exam.short_name,
               description=series.description, price_paise=series.price_paise, validity_days=series.validity_days,
               is_free=series.is_free, test_count=len(items), free_tests=sum(1 for _, t in items if t.is_free),
               access=_access(db, user, series), contents=_contents(items),
               open_contents=_open_tests(db, exam), coming=_coming(items),
               offer_code=offer.code if off else None, offer_price_paise=series.price_paise - off if off else None,
               admin_view=bool(user and opens_every_test(user)), **extra)


@router.get("/offer", response_model=LaunchOffer | None)
def current_offer(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    """The launch offer for the home page banner, or null when there is none (ended or used up)."""
    c = service.launch_offer(db, settings.launch_offer_code)
    if c is None:
        return None
    return LaunchOffer(code=c.code, percent=c.value if c.kind == CouponKind.PERCENT else None,
                       discount_paise=c.value if c.kind != CouponKind.PERCENT else None,
                       left=None if c.max_redemptions is None else c.max_redemptions - c.redemptions,
                       total=c.max_redemptions, valid_until=c.valid_until)


@router.get("/early-offer", response_model=EarlyOffer | None)
def early_offer(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    """Free for the first students: places left, or null once they are all taken."""
    total = settings.early_free_students
    left = early.places_left(db, total) if total > 0 else 0
    return EarlyOffer(total=total, left=left) if left else None


@router.post("/early-offer/claim", response_model=list[str])
def claim_early_offer(user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db),
                      settings: Settings = Depends(get_settings), audit: CsvAuditLog = Depends(get_audit_log)):
    """A logged-in student takes a place (login does this by itself; this is for a session from before the offer).
    Returns the packs opened now."""
    given = early.give(db, user, settings.early_free_students)
    if given:
        db.commit()
        audit.record(user.id, "early.free", user.id, {"packs": given})
    return given


@router.get("/series", response_model=list[SeriesCard])
def list_series(exam: str | None = Query(None, max_length=40), user: UserRecord | None = Depends(get_optional_user),
                db: Session = Depends(get_db)):
    query = select(TestSeries, Examination).join(Examination, Examination.id == TestSeries.examination_id) \
        .where(TestSeries.is_active)
    if exam:
        query = query.where(Examination.code == exam.upper())
    rows = db.execute(query.order_by(Examination.display_order, TestSeries.price_paise)).all()
    return [_card(db, s, e, user) for s, e in rows]


@router.get("/series/{slug}", response_model=SeriesDetail)
def series_detail(slug: str, user: UserRecord | None = Depends(get_optional_user), db: Session = Depends(get_db),
                  settings: Settings = Depends(get_settings)):
    series = service.get_series(db, slug)
    exam = db.get(Examination, series.examination_id)
    tests = []
    for item, test in service.published_items(db, series):
        if test.release_at and clock.aware(test.release_at) > clock.now() and item.available_from is None:
            available = clock.aware(test.release_at)
        else:
            available = clock.aware(item.available_from)
        full = engine.load_test(db, test.id)
        tests.append(SeriesTest(slug=test.slug, title=test.title, kind=test.kind, duration_minutes=test.duration_minutes,
                                question_count=len(engine.items(full)), is_free=test.is_free, available_from=available))
    upi = settings.payments_provider == "upi"
    return _card(db, series, exam, user, SeriesDetail, tests=tests, payments_mode=settings.payments_provider,
                 upi_id=settings.upi_id if upi else None, upi_name=(settings.upi_name or None) if upi else None)


@router.post("/series/{slug}/enroll", response_model=MyAccess)
def enroll_free(slug: str, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db),
                audit: CsvAuditLog = Depends(get_audit_log)):
    series = service.get_series(db, slug)
    if not (series.is_free or series.price_paise == 0):
        raise HTTPException(422, detail="This series is paid: buy it to get access.")
    e = service.active_entitlement(db, user.id, series.id) or service.grant(
        db, user.id, series, series.validity_days, EntitlementSource.FREE)
    db.commit()
    audit.record(user.id, "series.enroll", series.slug)
    return _my_access(db, e)


@router.post("/series/{slug}/quote", response_model=Quote)
def quote(slug: str, body: QuoteIn, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    series = service.get_series(db, slug)
    listed, discount, coupon = service.price(db, series, body.coupon_code, user.id)
    return Quote(list_price_paise=listed, discount_paise=discount, amount_paise=listed - discount,
                 coupon_code=coupon.code if coupon else None, validity_days=series.validity_days)


def _checkout(order: Order, gateway, settings: Settings, user: UserRecord) -> Checkout:
    return Checkout(order_id=order.id, status=order.status, provider=order.provider, amount_paise=order.amount_paise,
                    currency=order.currency, razorpay_order_id=order.razorpay_order_id,
                    key_id=gateway.key_id if order.razorpay_order_id else None, business_name=settings.business_name,
                    description=order.series_title or "Test series",
                    prefill={"name": user.name, "email": user.email, "contact": user.phone})


@router.post("/series/{slug}/orders", response_model=Checkout)
def create_order(slug: str, body: OrderIn, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db),
                 gateway=Depends(get_gateway), settings: Settings = Depends(get_settings),
                 audit: CsvAuditLog = Depends(get_audit_log)):
    series = service.get_series(db, slug)
    if settings.payments_provider == "upi":
        listed, discount, _ = service.price(db, series, body.coupon_code, user.id)
        if listed - discount > 0:
            raise HTTPException(422, detail="Online checkout is off: pay by UPI using the QR code on this page.")
    order = service.create_order(db, user.id, series, body.coupon_code, body.idempotency_key, gateway)
    db.commit()
    audit.record(user.id, "order.create", str(order.id), {"series": slug, "amount_paise": order.amount_paise})
    return _checkout(order, gateway, settings, user)


@router.post("/series/{slug}/upi-claim", response_model=UpiClaimOut, status_code=201)
def upi_claim(slug: str, body: UpiClaimIn, tasks: BackgroundTasks, user: UserRecord = Depends(get_current_user),
              db: Session = Depends(get_db), settings: Settings = Depends(get_settings),
              audit: CsvAuditLog = Depends(get_audit_log)):
    """A student says they paid the owner's UPI ID: file it under Admin > Messages (and email it) for the owner to
    check in the bank app and then give access in Admin > Sales. Nothing is unlocked here."""
    if settings.payments_provider != "upi":
        raise HTTPException(404, detail="Not found.")
    series = service.get_series(db, slug)
    if series.is_free:
        raise HTTPException(422, detail="This pack is free: enrol instead.")
    have = service.active_entitlement(db, user.id, series.id)
    if have and clock.aware(have.valid_until) > clock.now() + timedelta(days=EXTEND_DAYS):
        raise HTTPException(409, detail="You already have this pack, so there is nothing to pay. If you have already "
                                        "paid, write to us from the Contact page.")
    since = clock.now() - timedelta(hours=24)
    recent = db.scalar(select(func.count()).where(ContactMessage.email == user.email,
                                                  ContactMessage.message.like("UPI payment%"),
                                                  ContactMessage.created_at >= since)) or 0
    if recent >= 5:
        raise HTTPException(429, detail="You have sent several payment details today. We will check them soon.")
    text = (f"UPI payment for: {series.title} (/series/{series.slug})\n"
            f"Amount paid (as entered by the student): Rs {body.amount_rupees}\n"
            f"UPI reference number (UTR): {body.utr}\n\n"
            f"Check this reference in your bank or UPI app. If the money arrived, give access in Admin > Sales > Student access "
            f"(365 days), with the email {user.email}.")
    page = f"/series/{series.slug}"
    db.add(ContactMessage(name=user.name or user.email, phone=body.phone, email=user.email, message=text, page=page))
    db.commit()
    audit.record(user.id, "upi.claim", series.slug, {"utr": body.utr, "amount_rupees": body.amount_rupees})
    msg = notice(settings, user.name or user.email, body.phone, user.email, text, page)
    if msg is not None:
        msg.replace_header("Subject", f"UPI payment {body.utr} for {series.title}")
        tasks.add_task(send_notice, settings, msg)
    return UpiClaimOut(message="Thank you! We have your payment details. Your pack will be unlocked after we check "
                               "the payment, usually within a few hours. You will see it under My purchases.")


@router.post("/orders/{order_id}/verify", response_model=OrderOut)
def verify(order_id: uuid.UUID, body: VerifyIn, user: UserRecord = Depends(get_current_user),
           db: Session = Depends(get_db), gateway=Depends(get_gateway), audit: CsvAuditLog = Depends(get_audit_log)):
    order = service.get_order(db, order_id, user.id, lock=True)
    was_paid = order.status == OrderStatus.PAID
    service.verify_checkout(db, order, body.razorpay_order_id, body.razorpay_payment_id, body.razorpay_signature,
                            gateway)
    db.commit()
    if not was_paid:
        audit.record(user.id, "payment.verified", str(order.id), {"payment": body.razorpay_payment_id,
                                                                    "amount_paise": order.amount_paise})
    return order_out(db, order)


@router.post("/orders/{order_id}/simulate-payment", response_model=OrderOut)
def simulate_payment(order_id: uuid.UUID, user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db),
                     gateway=Depends(get_gateway), settings: Settings = Depends(get_settings)):
    """Development only: pretend Razorpay took the payment, then verify it the normal way."""
    if not (settings.is_development and isinstance(gateway, gateways.FakeGateway)):
        raise HTTPException(404, detail="Not found.")
    order = service.get_order(db, order_id, user.id, lock=True)
    if order.status != OrderStatus.CREATED or not order.razorpay_order_id:
        raise HTTPException(409, detail="This order cannot be paid.")
    payment_id, signature = gateway.pay(order.razorpay_order_id, order.amount_paise)
    service.verify_checkout(db, order, order.razorpay_order_id, payment_id, signature, gateway)
    db.commit()
    return order_out(db, order)


@router.post("/payments/razorpay/webhook")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db), gateway=Depends(get_gateway)):
    body = await request.body()
    if len(body) > 1_000_000:
        raise HTTPException(413, detail="Too large.")
    try:
        payload = json.loads(body)
    except ValueError as exc:
        raise HTTPException(400, detail="Invalid JSON.") from exc
    result = service.handle_webhook(db, body, request.headers.get("x-razorpay-signature", ""),
                                    request.headers.get("x-razorpay-event-id"), payload, gateway)
    if result == "invalid":
        raise HTTPException(400, detail="Invalid signature.")
    return {"status": result}


def order_out(db: Session, order: Order) -> OrderOut:
    series = db.get(TestSeries, order.series_id)
    coupon = db.get(Coupon, order.coupon_id) if order.coupon_id else None
    payment = db.scalar(select(Payment).where(Payment.order_id == order.id).order_by(Payment.created_at.desc()))
    return OrderOut(order_id=order.id, series_slug=series.slug, series_title=order.series_title or series.title,
                    status=order.status, list_price_paise=order.list_price_paise, discount_paise=order.discount_paise,
                    amount_paise=order.amount_paise, coupon_code=coupon.code if coupon else None,
                    validity_days=order.validity_days, created_at=clock.aware(order.created_at),
                    paid_at=clock.aware(order.paid_at), payment_id=payment.razorpay_payment_id if payment else None,
                    failure_reason=order.failure_reason)


def _my_access(db: Session, e: Entitlement) -> MyAccess:
    series = db.get(TestSeries, e.series_id)
    exam = db.get(Examination, series.examination_id)
    now = clock.now()
    return MyAccess(series_slug=series.slug, series_title=series.title, exam_name=exam.short_name,
                    valid_from=clock.aware(e.valid_from), valid_until=clock.aware(e.valid_until), source=e.source,
                    active=clock.aware(e.valid_from) <= now < clock.aware(e.valid_until))


@router.get("/me/orders", response_model=list[OrderOut])
def my_orders(user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = db.scalars(select(Order).where(Order.user_id == uuid.UUID(user.id)).order_by(Order.created_at.desc()))
    return [order_out(db, o) for o in orders]


@router.get("/me/access", response_model=list[MyAccess])
def my_access(user: UserRecord = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Entitlement).where(Entitlement.user_id == uuid.UUID(user.id))
                      .order_by(Entitlement.valid_until.desc()))
    return [_my_access(db, e) for e in rows]
