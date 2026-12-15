from collections.abc import AsyncIterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_settings = get_settings()
_pool = {} if _settings.database_url.startswith("sqlite") else {
    "pool_size": _settings.db_pool_size, "max_overflow": _settings.db_max_overflow, "pool_recycle": 1800}
engine = create_engine(_settings.database_url, pool_pre_ping=True, **_pool)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


async def get_db() -> AsyncIterator[Session]:
    """One session per request.

    Async on purpose: FastAPI then opens and closes it on the event loop instead of in a
    worker thread. With a sync dependency, under load every thread can be busy waiting for
    a pooled connection while the connections are only returned by teardowns that are
    themselves waiting for a free thread: a deadlock until the pool timeout (found by the
    Week 8 load test). Creating a Session does no I/O; close() returns the connection.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
