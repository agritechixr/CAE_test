"""Admin: test series, prices, coupons, orders, sales and student access."""
import re
import uuid
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore, UserRecord
from app.auth.deps import get_audit_log, get_user_store, require_admin
from app.auth.validation import parse_identifier
from app.commerce import service
from app.core import clock
from app.core.db import get_db
from app.models import Coupon, Entitlement, Examination, MockTest, Order, TestSeries, TestSeriesItem
from app.models.enums import EntitlementSource, OrderStatus, PublishStatus
from app.api.v1.series import order_out
from app.schemas.commerce import (
    AccessRow, AdminOrder, AdminSeries, AdminSeriesItem, CouponIn, CouponOut, GrantIn, RevokeIn, SalesSummary,
    SeriesIn,
)

router = APIRouter(prefix="/admin", tags=["admin: test series and sales"])


def paise(rupees: float | int | None) -> int | None:
    if rupees is None:
        return None
    return int((Decimal(str(rupees)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _slug(title: str) -> str:
    return (re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:110] or "series") + "-" + uuid.uuid4().hex[:5]


def _series_out(db: Session, s: TestSeries, warnings: list[str] | None = None) -> AdminSeries:
    exam = db.get(Examination, s.examination_id)
    tests = {t.id: t for t in db.scalars(select(MockTest).where(MockTest.id.in_([i.mock_test_id for i in s.items])))}
    now = clock.now()
    paid = db.execute(select(func.count(), func.coalesce(func.sum(Order.amount_paise), 0))
                      .where(Order.series_id == s.id, Order.status == OrderStatus.PAID)).one()
    students = db.scalar(select(func.count()).select_from(Entitlement).where(
        Entitlement.series_id == s.id, Entitlement.valid_from <= now, Entitlement.valid_until > now)) or 0
    return AdminSeries(
        id=s.id, slug=s.slug, title=s.title, exam_code=exam.code, exam_name=exam.short_name, description=s.description,
        price_paise=s.price_paise, validity_days=s.validity_days, is_free=s.is_free, is_active=s.is_active,
        items=[AdminSeriesItem(test_id=i.mock_test_id, title=tests[i.mock_test_id].title,
                               status=tests[i.mock_test_id].status.value, kind=tests[i.mock_test_id].kind,
                               is_free=tests[i.mock_test_id].is_free, available_from=clock.aware(i.available_from))
               for i in s.items],
        students_with_access=students, paid_orders=paid[0], revenue_paise=int(paid[1]), warnings=warnings or [])


def _apply(db: Session, s: TestSeries, body: SeriesIn) -> list[str]:
    exam = db.scalar(select(Examination).where(Examination.code == body.exam_code))
    if exam is None:
        raise HTTPException(422, detail=f"Unknown exam code {body.exam_code!r}.")
    price = paise(body.price_rupees)
    if not body.is_free and price < service.MIN_PAYMENT_PAISE:
        raise HTTPException(422, detail="A paid series must cost at least ₹1 (or mark it free).")
    ids = [i.test_id for i in body.items]
    if len(ids) != len(set(ids)):
        raise HTTPException(422, detail="A test appears twice in the series.")
    tests = {t.id: t for t in db.scalars(select(MockTest).where(MockTest.id.in_(ids)))} if ids else {}
    missing = [i for i in ids if i not in tests]
    if missing:
        raise HTTPException(422, detail=f"Unknown test id(s): {missing}.")
    s.title, s.examination_id, s.description = body.title.strip(), exam.id, (body.description or "").strip() or None
    s.price_paise = 0 if body.is_free else price
    s.validity_days, s.is_free, s.is_active = body.validity_days, body.is_free, body.is_active
    db.add(s)
    s.items.clear()
    db.flush()
    for pos, item in enumerate(body.items):
        s.items.append(TestSeriesItem(mock_test_id=item.test_id, position=pos, available_from=item.available_from))
    warnings = [f"“{tests[i].title}” is not published: students will not see it until it is."
                for i in ids if tests[i].status != PublishStatus.PUBLISHED]
    warnings += [f"“{tests[i].title}” is for another exam." for i in ids if tests[i].examination_id != exam.id]
    if not ids:
        warnings.append("The series has no tests yet.")
    return warnings


# ---------------- series ----------------

@router.get("/series", response_model=list[AdminSeries])
def list_series(admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    return [_series_out(db, s) for s in db.scalars(select(TestSeries).order_by(TestSeries.created_at.desc()))]


@router.post("/series", response_model=AdminSeries, status_code=201)
def create_series(body: SeriesIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                  audit: CsvAuditLog = Depends(get_audit_log)):
    s = TestSeries(slug=_slug(body.title))
    warnings = _apply(db, s, body)
    db.commit()
    audit.record(admin.id, "series.create", s.slug, {"price_paise": s.price_paise})
    return _series_out(db, s, warnings)


def _get(db: Session, series_id: int) -> TestSeries:
    s = db.get(TestSeries, series_id)
    if s is None:
        raise HTTPException(404, detail="Series not found.")
    return s


@router.get("/series/{series_id}", response_model=AdminSeries)
def get_series(series_id: int, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    return _series_out(db, _get(db, series_id))


@router.put("/series/{series_id}", response_model=AdminSeries)
def update_series(series_id: int, body: SeriesIn, admin: UserRecord = Depends(require_admin),
                  db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log)):
    s = _get(db, series_id)
    old_price = s.price_paise
    warnings = _apply(db, s, body)
    db.commit()
    audit.record(admin.id, "series.edit", s.slug, {"price_paise": [old_price, s.price_paise]}
                 if old_price != s.price_paise else None)
    return _series_out(db, s, warnings)


@router.delete("/series/{series_id}", status_code=204)
def delete_series(series_id: int, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                  audit: CsvAuditLog = Depends(get_audit_log)):
    s = _get(db, series_id)
    if db.scalar(select(func.count()).select_from(Order).where(Order.series_id == s.id)):
        raise HTTPException(409, detail="Students have ordered this series: hide it (inactive) instead of deleting.")
    slug = s.slug
    for c in db.scalars(select(Coupon).where(Coupon.series_id == s.id)):
        c.series_id, c.is_active = None, False  # keep the coupon record, but switch it off
    db.delete(s)
    db.commit()
    audit.record(admin.id, "series.delete", slug)
    return Response(status_code=204)


# ---------------- coupons ----------------

def _coupon_out(db: Session, c: Coupon, store: CsvUserStore) -> CouponOut:
    slug = db.scalar(select(TestSeries.slug).where(TestSeries.id == c.series_id)) if c.series_id else None
    student = None
    if c.user_id:
        u = store.get(str(c.user_id))
        student = (u.email or u.phone) if u else "a removed account"
    return CouponOut(id=c.id, code=c.code, kind=c.kind, value=c.value, max_discount_paise=c.max_discount_paise,
                     min_order_paise=c.min_order_paise, series_slug=slug, max_redemptions=c.max_redemptions,
                     redemptions=c.redemptions, valid_from=clock.aware(c.valid_from),
                     valid_until=clock.aware(c.valid_until), is_active=c.is_active, student=student)


def _student_id(store: CsvUserStore, identifier: str | None) -> uuid.UUID | None:
    if not identifier or not identifier.strip():
        return None
    try:
        kind, value = parse_identifier(identifier.strip())
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    user = store.find(email=value) if kind == "email" else store.find(phone=value)
    if user is None:
        raise HTTPException(422, detail="No student has signed up with that email or mobile number yet. "
                                        "Ask them to sign up first, then make the coupon.")
    return uuid.UUID(user.id)


def _apply_coupon(db: Session, c: Coupon, body: CouponIn, store: CsvUserStore) -> None:
    if body.kind.value == "percent" and body.value > 100:
        raise HTTPException(422, detail="A percentage coupon can be at most 100%.")
    if body.valid_from and body.valid_until and body.valid_until <= body.valid_from:
        raise HTTPException(422, detail="The coupon must end after it starts.")
    series_id = None
    if body.series_slug:
        series_id = db.scalar(select(TestSeries.id).where(TestSeries.slug == body.series_slug))
        if series_id is None:
            raise HTTPException(422, detail="Unknown series.")
    c.code, c.kind = body.code, body.kind
    c.value = body.value if body.kind.value == "percent" else paise(body.value)
    c.max_discount_paise, c.min_order_paise = paise(body.max_discount_rupees), paise(body.min_order_rupees)
    c.series_id, c.max_redemptions = series_id, body.max_redemptions
    c.valid_from, c.valid_until, c.is_active = body.valid_from, body.valid_until, body.is_active
    c.user_id = _student_id(store, body.student)


@router.get("/coupons", response_model=list[CouponOut])
def list_coupons(admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                 store: CsvUserStore = Depends(get_user_store)):
    return [_coupon_out(db, c, store) for c in db.scalars(select(Coupon).order_by(Coupon.created_at.desc()))]


@router.post("/coupons", response_model=CouponOut, status_code=201)
def create_coupon(body: CouponIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                  audit: CsvAuditLog = Depends(get_audit_log), store: CsvUserStore = Depends(get_user_store)):
    if db.scalar(select(Coupon).where(Coupon.code == body.code)):
        raise HTTPException(409, detail=f"Coupon {body.code} already exists.")
    c = Coupon()
    _apply_coupon(db, c, body, store)
    db.add(c)
    db.commit()
    audit.record(admin.id, "coupon.create", c.code, {"kind": c.kind.value, "value": c.value,
                                                     "student": str(c.user_id) if c.user_id else None})
    return _coupon_out(db, c, store)


@router.put("/coupons/{coupon_id}", response_model=CouponOut)
def update_coupon(coupon_id: int, body: CouponIn, admin: UserRecord = Depends(require_admin),
                  db: Session = Depends(get_db), audit: CsvAuditLog = Depends(get_audit_log),
                  store: CsvUserStore = Depends(get_user_store)):
    c = db.get(Coupon, coupon_id)
    if c is None:
        raise HTTPException(404, detail="Coupon not found.")
    if body.code != c.code and db.scalar(select(Coupon).where(Coupon.code == body.code)):
        raise HTTPException(409, detail=f"Coupon {body.code} already exists.")
    _apply_coupon(db, c, body, store)
    db.commit()
    audit.record(admin.id, "coupon.edit", c.code)
    return _coupon_out(db, c, store)


# ---------------- orders, sales, access ----------------

def _users(store: CsvUserStore) -> dict[str, UserRecord]:
    return {u.id: u for u in store.all()}


@router.get("/orders", response_model=list[AdminOrder])
def list_orders(status: OrderStatus | None = None, limit: int = Query(200, ge=1, le=1000),
                admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                store: CsvUserStore = Depends(get_user_store)):
    query = select(Order)
    if status:
        query = query.where(Order.status == status)
    users = _users(store)
    out = []
    for o in db.scalars(query.order_by(Order.created_at.desc()).limit(limit)):
        u = users.get(str(o.user_id))
        out.append(AdminOrder(**order_out(db, o).model_dump(), user_id=o.user_id, user_name=u.name if u else None,
                              user_email=u.email if u else None, provider=o.provider,
                              razorpay_order_id=o.razorpay_order_id))
    return out


@router.get("/sales", response_model=SalesSummary)
def sales(admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    counts = dict(db.execute(select(Order.status, func.count()).group_by(Order.status)).all())
    revenue = db.scalar(select(func.coalesce(func.sum(Order.amount_paise), 0)).where(Order.status == OrderStatus.PAID))
    now = clock.now()
    active = db.scalar(select(func.count(func.distinct(Entitlement.user_id))).where(
        Entitlement.valid_from <= now, Entitlement.valid_until > now)) or 0
    return SalesSummary(paid_orders=counts.get(OrderStatus.PAID, 0), revenue_paise=int(revenue or 0),
                        refunded_orders=counts.get(OrderStatus.REFUNDED, 0),
                        pending_orders=counts.get(OrderStatus.CREATED, 0),
                        failed_orders=counts.get(OrderStatus.FAILED, 0), active_students=active)


def _access_row(db: Session, e: Entitlement, users: dict[str, UserRecord]) -> AccessRow:
    s = db.get(TestSeries, e.series_id)
    u = users.get(str(e.user_id))
    now = clock.now()
    return AccessRow(user_id=e.user_id, user_name=u.name if u else None, user_email=u.email if u else None,
                     series_slug=s.slug, series_title=s.title, source=e.source, valid_from=clock.aware(e.valid_from),
                     valid_until=clock.aware(e.valid_until), note=e.note,
                     active=clock.aware(e.valid_from) <= now < clock.aware(e.valid_until))


@router.get("/access", response_model=list[AccessRow])
def list_access(series: str | None = None, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                store: CsvUserStore = Depends(get_user_store)):
    query = select(Entitlement)
    if series:
        query = query.where(Entitlement.series_id.in_(select(TestSeries.id).where(TestSeries.slug == series)))
    users = _users(store)
    return [_access_row(db, e, users) for e in db.scalars(query.order_by(Entitlement.valid_until.desc()).limit(1000))]


@router.post("/access/grant", response_model=AccessRow)
def grant_access(body: GrantIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                 store: CsvUserStore = Depends(get_user_store), audit: CsvAuditLog = Depends(get_audit_log)):
    try:
        kind, value = parse_identifier(body.identifier)
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    user = store.find(email=value) if kind == "email" else store.find(phone=value)
    if user is None:
        raise HTTPException(404, detail="No student with that email or mobile number.")
    series = service.get_series(db, body.series_slug, active_only=False)
    e = service.grant(db, user.id, series, body.days, EntitlementSource.ADMIN_GRANT, note=body.note)
    db.commit()
    audit.record(admin.id, "access.grant", user.id, {"series": series.slug, "days": body.days, "note": body.note})
    return _access_row(db, e, {user.id: user})


@router.post("/access/revoke", response_model=AccessRow)
def revoke_access(body: RevokeIn, admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db),
                  store: CsvUserStore = Depends(get_user_store), audit: CsvAuditLog = Depends(get_audit_log)):
    series = service.get_series(db, body.series_slug, active_only=False)
    e = service.revoke(db, str(body.user_id), series.id, body.note)
    if e is None:
        raise HTTPException(404, detail="This student has no access to that series.")
    db.commit()
    audit.record(admin.id, "access.revoke", str(body.user_id), {"series": series.slug, "note": body.note})
    return _access_row(db, e, _users(store))
