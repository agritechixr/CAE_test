"""Send the queued notifications: python -m app.push.send (run every 15 minutes by a LaunchAgent)."""
import logging

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.push import queue_opened, send_due

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        opened = queue_opened(db)
        print({"opened": opened, **send_due(db, get_settings())})
