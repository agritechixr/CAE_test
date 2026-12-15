"""Diagram/image uploads for questions, stored on disk under settings.media_dir.

Only PNG, JPEG, GIF and WebP are accepted, recognised by their first bytes
(not the file name or the browser's claimed type). SVG is refused: it can
carry scripts.
"""
import uuid
from pathlib import Path

MAX_IMAGE_BYTES = 2 * 1024 * 1024

SIGNATURES = [
    (b"\x89PNG\r\n\x1a\n", "image/png", "png"),
    (b"\xff\xd8\xff", "image/jpeg", "jpg"),
    (b"GIF87a", "image/gif", "gif"),
    (b"GIF89a", "image/gif", "gif"),
]


class MediaError(Exception):
    pass


def sniff(data: bytes) -> tuple[str, str]:
    """Return (content type, extension) or raise MediaError."""
    for magic, content_type, ext in SIGNATURES:
        if data.startswith(magic):
            return content_type, ext
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", "webp"
    raise MediaError("Upload a PNG, JPEG, GIF or WebP image.")


def save(media_dir: str, data: bytes) -> tuple[str, str]:
    """Store the image; returns (storage key, content type)."""
    if not data:
        raise MediaError("The file is empty.")
    if len(data) > MAX_IMAGE_BYTES:
        raise MediaError(f"Images must be under {MAX_IMAGE_BYTES // (1024 * 1024)} MB.")
    content_type, ext = sniff(data)
    key = f"{uuid.uuid4().hex}.{ext}"
    folder = Path(media_dir)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / key).write_bytes(data)
    return key, content_type


def path_for(media_dir: str, key: str) -> Path | None:
    """The file for a storage key, or None for anything that is not a key we created."""
    stem, _, ext = key.partition(".")
    if len(stem) != 32 or not all(c in "0123456789abcdef" for c in stem) or ext not in {"png", "jpg", "gif", "webp"}:
        return None
    path = Path(media_dir) / key
    return path if path.is_file() else None
