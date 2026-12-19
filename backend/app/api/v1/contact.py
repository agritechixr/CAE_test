"""The public contact form, and the admin list of messages sent through it."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.csv_store import UserRecord
from app.auth.deps import require_admin
from app.contact import notice, send_notice
from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.models import ContactMessage
from app.schemas.contact import AdminContactMessage, ContactIn, ContactOut, ContactPage, HandledIn

router = APIRouter(tags=["contact"])

THANKS = "Thank you! Your message has been sent. We will get back to you soon."


@router.post("/contact", response_model=ContactOut, status_code=201)
def send_message(body: ContactIn, tasks: BackgroundTasks, db: Session = Depends(get_db),
                 settings: Settings = Depends(get_settings)):
    if body.website:  # the hidden field: a bot. Answer as usual so it learns nothing.
        return ContactOut(message=THANKS)
    db.add(ContactMessage(name=body.name, phone=body.phone, email=body.email, message=body.message,
                          page=body.page))
    db.commit()
    msg = notice(settings, body.name, body.phone, body.email, body.message, body.page)
    if msg is not None:
        tasks.add_task(send_notice, settings, msg)
    return ContactOut(message=THANKS)


@router.get("/admin/messages", response_model=ContactPage)
def list_messages(handled: bool | None = False, page: int = Query(1, ge=1),
                  admin: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    query = select(ContactMessage)
    if handled is not None:
        query = query.where(ContactMessage.handled == handled)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(ContactMessage.created_at.desc(), ContactMessage.id.desc())
                      .offset((page - 1) * 50).limit(50))
    open_count = db.scalar(select(func.count()).where(ContactMessage.handled.is_(False))) or 0
    return ContactPage(items=[AdminContactMessage.model_validate(r, from_attributes=True) for r in rows],
                       total=total, open=open_count)


@router.patch("/admin/messages/{message_id}", response_model=AdminContactMessage)
def mark_message(message_id: int, body: HandledIn, admin: UserRecord = Depends(require_admin),
                 db: Session = Depends(get_db)):
    row = db.get(ContactMessage, message_id)
    if row is None:
        raise HTTPException(404, "Message not found.")
    row.handled = body.handled
    db.commit()
    return AdminContactMessage.model_validate(row, from_attributes=True)
