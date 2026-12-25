from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1 import (
    admin, admin_catalog, admin_commerce, admin_documents, admin_questions, admin_reports, admin_tests, auth, catalog, contact, email_prefs, insights, me, media, news, notices, owner, research, practice, free,
    series, student_tests,
)
from app.core.config import get_settings
from app.core.ratelimit import ConcurrencyLimit, RateLimiter, SecurityHeaders
from app.core.db import get_db

settings = get_settings()
settings.check_production_safety()


app = FastAPI(title=settings.app_name, version="1.0.0-beta",
              # API docs only in development: no need to publish the full API map.
              docs_url="/docs" if settings.is_development else None,
              redoc_url=None, openapi_url="/openapi.json" if settings.is_development else None)
# Middleware added last runs first: CORS -> rate limits -> security headers -> concurrency limit.
# Innermost: only as many requests in the app as there are database connections.
app.add_middleware(ConcurrencyLimit, limit=settings.db_pool_size + settings.db_max_overflow)
app.add_middleware(SecurityHeaders)
app.add_middleware(RateLimiter, enabled=settings.rate_limits)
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
app.include_router(admin_reports.router, prefix="/api/v1")
app.include_router(student_tests.router, prefix="/api/v1")
app.include_router(series.router, prefix="/api/v1")
app.include_router(admin_commerce.router, prefix="/api/v1")
app.include_router(media.router, prefix="/api/v1")
app.include_router(contact.router, prefix="/api/v1")
app.include_router(notices.router, prefix="/api/v1")
app.include_router(news.router, prefix="/api/v1")
app.include_router(research.router, prefix="/api/v1")
app.include_router(email_prefs.router, prefix="/api/v1")
app.include_router(practice.router, prefix="/api/v1")
app.include_router(free.router, prefix="/api/v1")
app.include_router(owner.router, prefix="/api/v1")
app.include_router(insights.router, prefix="/api/v1")


@app.get("/health", tags=["ops"])
@app.get("/api/health", tags=["ops"])  # same check, reachable through the website's /api proxy
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
