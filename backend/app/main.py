from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1 import (
    admin, admin_catalog, admin_documents, admin_questions, admin_tests, auth, catalog, me, media, student_tests,
)
from app.core.config import get_settings
from app.core.db import get_db

settings = get_settings()
settings.check_production_safety()

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(catalog.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(me.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(admin_questions.router, prefix="/api/v1")
app.include_router(admin_catalog.router, prefix="/api/v1")
app.include_router(admin_documents.router, prefix="/api/v1")
app.include_router(admin_tests.router, prefix="/api/v1")
app.include_router(student_tests.router, prefix="/api/v1")
app.include_router(media.router, prefix="/api/v1")


@app.get("/health", tags=["ops"])
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
