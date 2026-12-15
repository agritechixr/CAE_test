"""Private source documents: previous-year papers, answer keys, notes.

The file itself lives in storage (local folder now, cloud object storage
later); the database keeps only its storage key and description.
"""
import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, int_pk, str_enum
from app.models.enums import DocumentKind


class Document(TimestampMixin, Base):
    __tablename__ = "documents"

    id: Mapped[int_pk]
    public_id: Mapped[uuid.UUID] = mapped_column(unique=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(300))
    kind: Mapped[DocumentKind] = mapped_column(str_enum(DocumentKind, "document_kind"), index=True)
    examination_id: Mapped[int | None] = mapped_column(ForeignKey("examinations.id", ondelete="SET NULL"), index=True)
    subject_id: Mapped[int | None] = mapped_column(ForeignKey("subjects.id", ondelete="SET NULL"))
    year: Mapped[int | None]
    paper: Mapped[str | None] = mapped_column(String(100))  # e.g. "Paper 1", "Set A"
    notes: Mapped[str | None] = mapped_column(Text)

    original_filename: Mapped[str] = mapped_column(String(300))
    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    content_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64), unique=True)  # the same file is stored once
    page_count: Mapped[int | None]
    uploaded_by_id: Mapped[uuid.UUID | None]  # CSV user id
    last_extracted_at: Mapped[datetime | None]
