"""A student's email choices: the weekly email can be turned off from a link in every email."""
import uuid
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EmailPref(Base):
    __tablename__ = "email_prefs"

    user_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    weekly: Mapped[bool] = mapped_column(default=True)
    weekly_sent_at: Mapped[datetime | None]  # the last weekly email: never two in one week
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
