"""Admin-only user management."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.auth.audit import CsvAuditLog
from app.auth.csv_store import CsvUserStore, UserRecord
from app.auth.deps import get_audit_log, get_user_store, require_admin
from app.auth.service import to_out
from app.core.db import get_db
from app.owner.stats import iso, last_seen, last_visits
from app.schemas.auth import AdminUserOut, AdminUserUpdateIn

router = APIRouter(prefix="/admin", tags=["admin"])


def to_admin_out(user: UserRecord, visits: dict[str, datetime]) -> AdminUserOut:
    return AdminUserOut(**to_out(user).model_dump(), is_active=user.is_active, last_login_at=user.last_login_at,
                        last_seen_at=iso(last_seen(user, visits)) or "")


@router.get("/users", response_model=list[AdminUserOut])
def list_users(
    q: str = Query("", max_length=100, description="Search name, email or phone"),
    role: str | None = Query(None, pattern="^(student|tester|admin)$"),
    admin: UserRecord = Depends(require_admin),
    store: CsvUserStore = Depends(get_user_store),
    db: Session = Depends(get_db),
):
    needle = q.strip().lower()
    users = [
        u for u in store.all()
        if (not role or u.role == role)
        and (not needle or needle in u.name.lower() or needle in u.email or needle in u.phone)
    ]
    users.sort(key=lambda u: u.created_at, reverse=True)
    visits = last_visits(db)
    return [to_admin_out(u, visits) for u in users]


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(
    user_id: str,
    body: AdminUserUpdateIn,
    admin: UserRecord = Depends(require_admin),
    store: CsvUserStore = Depends(get_user_store),
    db: Session = Depends(get_db),
    audit: CsvAuditLog = Depends(get_audit_log),
):
    target = store.get(user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    if target.id == admin.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot change your own role or status.")
    changes: dict[str, object] = {}
    if body.role is not None and body.role != target.role:
        changes["role"] = body.role
    if body.is_active is not None and body.is_active != target.is_active:
        changes["is_active"] = body.is_active
        if not body.is_active:
            changes["session_version"] = target.session_version + 1  # log them out now
    if not changes:
        return to_admin_out(target, last_visits(db))
    updated = store.update(target.id, **changes)
    audit.record(admin.id, "admin.user.update", target.id,
                 {k: v for k, v in changes.items() if k != "session_version"})
    return to_admin_out(updated, last_visits(db))
