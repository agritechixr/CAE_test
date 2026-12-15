"""The server clock. Test timing always uses this, never the browser's clock.

Tests replace `now` to move time forward.
"""
from datetime import UTC, datetime


def now() -> datetime:
    return datetime.now(UTC)


def aware(value: datetime | None) -> datetime | None:
    """Datetimes read back from SQLite are naive: treat them as UTC."""
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)
