"""Phone and browser notifications (Web Push).

Messages are queued in push_outbox (enqueue) when a full-length mock or previous-year paper is published (or, for
a test published with a later opening time, when that time comes: queue_opened) or an official notice is approved, and sent by `python -m app.push.send` (a job every 15 minutes). Messages are held
for HOLD_MINUTES so tests published together go out as one notification per exam ("5 new tests for GATE AG").
"""
import base64
import json
import logging
from collections import defaultdict
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.config import Settings
from app.models import Examination, PushMessage, PushSubscription

log = logging.getLogger(__name__)
HOLD_MINUTES = 10
MAX_SINGLE_NOTICES = 3  # more notices at once are sent as one message
DROP_AFTER_FAILURES = 5
TTL_SECONDS = 2 * 86400


@lru_cache
def _vapid(path: str):
    from py_vapid import Vapid01
    return Vapid01.from_file(path) if Path(path).is_file() else None


def public_key(settings: Settings) -> str | None:
    """The application server key browsers subscribe with (uncompressed P-256 point, base64url)."""
    vapid = _vapid(settings.vapid_private_key_file)
    if vapid is None:
        return None
    from cryptography.hazmat.primitives import serialization
    raw = vapid.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def enqueue(db: Session, kind: str, title: str, url: str, body: str = "", exam_code: str | None = None) -> None:
    db.add(PushMessage(kind=kind, title=title[:200], body=body, url=url[:500], exam_code=exam_code))


OPENED_LOOKBACK = timedelta(days=2)


def queue_opened(db: Session) -> int:
    """Queue the notification for published tests whose opening time (release_at) has now passed, once each.

    Publishing a test that opens later queues nothing (builder._announce); this runs before each send. A test
    counts as announced when the outbox already holds a message with its link."""
    from app.models import MockTest
    from app.models.enums import MockTestKind, PublishStatus
    now = clock.now()
    tests = db.scalars(select(MockTest).where(
        MockTest.status == PublishStatus.PUBLISHED, MockTest.demo_of_id.is_(None),
        MockTest.kind.in_([MockTestKind.FULL_LENGTH, MockTestKind.PREVIOUS_YEAR]),
        MockTest.release_at.is_not(None), MockTest.release_at <= now, MockTest.release_at >= now - OPENED_LOOKBACK))
    codes = dict(db.execute(select(Examination.id, Examination.code)).all())
    queued = 0
    for t in tests:
        url = f"/student/tests/{t.slug}"
        if db.scalar(select(PushMessage.id).where(PushMessage.url == url)) is None:
            enqueue(db, "test", t.title, url, exam_code=codes.get(t.examination_id))
            queued += 1
    if queued:
        db.commit()
    return queued


def _payloads(db: Session, due: list[PushMessage]) -> list[tuple[str | None, dict]]:
    """(exam code or None for everyone, {title, body, url}) for the messages that are due."""
    names = dict(db.execute(select(Examination.code, Examination.short_name)).all())
    out: list[tuple[str | None, dict]] = []
    tests: dict[str | None, list[PushMessage]] = defaultdict(list)
    notices = []
    for m in due:
        (tests[m.exam_code].append(m) if m.kind == "test" else notices.append(m))
    for code, msgs in tests.items():
        exam = names.get(code, code or "your exam")
        if len(msgs) == 1:
            out.append((code, {"title": f"New test: {msgs[0].title}", "body": msgs[0].body or f"Now open for {exam}.",
                               "url": msgs[0].url}))
        else:
            out.append((code, {"title": f"{len(msgs)} new tests for {exam}",
                               "body": "Full-length mocks and previous-year papers, now open.",
                               "url": f"/mock-tests?exam={code}" if code else "/mock-tests"}))
    if len(notices) <= MAX_SINGLE_NOTICES:
        for m in notices:
            out.append((None, {"title": m.title, "body": m.body or "New official notice", "url": m.url}))
    else:
        out.append((None, {"title": f"{len(notices)} new exam notifications",
                           "body": "New dates, forms and results from the official websites.", "url": "/"}))
    return out


def send_due(db: Session, settings: Settings, hold_minutes: int = HOLD_MINUTES) -> dict:
    vapid = _vapid(settings.vapid_private_key_file)
    if vapid is None:
        return {"sent": 0, "note": "No VAPID key: run python -m app.push.keys"}
    from pywebpush import WebPushException, webpush

    cutoff = clock.now() - timedelta(minutes=hold_minutes)
    due = list(db.scalars(select(PushMessage).where(PushMessage.sent_at.is_(None), PushMessage.created_at <= cutoff)
                          .order_by(PushMessage.id)))
    if not due:
        return {"sent": 0}
    subs = list(db.scalars(select(PushSubscription)))
    sent = removed = 0
    claims = {"sub": settings.site_url.rstrip("/")}
    for code, payload in _payloads(db, due):
        data = json.dumps(payload)
        for s in subs:
            if s.id is None or (code and s.exam_codes and code not in s.exam_codes):
                continue
            try:
                webpush({"endpoint": s.endpoint, "keys": {"p256dh": s.p256dh, "auth": s.auth}}, data=data,
                        vapid_private_key=vapid, vapid_claims=dict(claims), ttl=TTL_SECONDS)
                s.last_sent_at, s.failures = clock.now(), 0
                sent += 1
            except WebPushException as e:
                status = getattr(e.response, "status_code", None)
                s.failures += 1
                if status in (404, 410) or s.failures >= DROP_AFTER_FAILURES:  # unsubscribed or gone
                    db.delete(s)
                    s.id = None  # skip it for the rest of this run
                    removed += 1
                else:
                    log.warning("push failed (%s): %s", status, e)
    now = clock.now()
    for m in due:
        m.sent_at, m.sent_count = now, sent
    db.commit()
    return {"messages": len(due), "sent": sent, "removed": removed}
