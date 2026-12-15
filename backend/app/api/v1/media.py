"""Serves uploaded question images (public: students see them inside questions)."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.core.config import Settings, get_settings
from app.questions import media

router = APIRouter(tags=["media"])

CONTENT_TYPES = {"png": "image/png", "jpg": "image/jpeg", "gif": "image/gif", "webp": "image/webp"}


@router.get("/media/{key}")
def get_media(key: str, settings: Settings = Depends(get_settings)):
    path = media.path_for(settings.media_dir, key)
    if path is None:
        raise HTTPException(404, detail="Image not found.")
    return FileResponse(path, media_type=CONTENT_TYPES[path.suffix.lstrip(".")], headers={
        # Keys are random and files never change, so browsers may keep them.
        "cache-control": "public, max-age=31536000, immutable",
        "x-content-type-options": "nosniff",
        "content-security-policy": "default-src 'none'",
    })
