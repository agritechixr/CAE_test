"""Text recognition for scanned question papers (pages that are only pictures).

Pages are drawn at 200 dpi and read by a small on-device helper (Apple Vision; see backend/tools/ocr). Nothing leaves
this computer. The result is lines of text in reading order: two-column pages are read left column, then right,
with full-width lines (headings, long questions) kept in place between them.

OCR text is never trusted on its own: every question read this way carries a warning to check it against the PDF.
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

import pymupdf

DEFAULT_COMMAND = Path.home() / "agriengg-server" / "bin" / "agri-ocr"
DPI = 200
TIMEOUT_PER_PAGE = 20  # seconds; a page normally takes 1-2


def command() -> str | None:
    """Path of the OCR helper, or None when it is not installed (extraction then explains that)."""
    configured = os.environ.get("OCR_COMMAND", "").strip()
    path = Path(configured).expanduser() if configured else DEFAULT_COMMAND
    return str(path) if path.is_file() and os.access(path, os.X_OK) else None


def reading_order(lines: list[dict]) -> list[str]:
    """Lines of one page in reading order. Each line: {t, x, y, w} as fractions of the page (y from the top)."""
    full, left, right = [], [], []
    for ln in lines:
        text = str(ln.get("t", "")).strip()
        if not text:
            continue
        x, y, w = float(ln.get("x", 0)), float(ln.get("y", 0)), float(ln.get("w", 0))
        if w > 0.6:
            full.append((y, x, text))
        elif x + w / 2 < 0.5:
            left.append((y, x, text))
        else:
            right.append((y, x, text))
    if len(left) < 3 or len(right) < 3:  # one column: top to bottom
        return [t for _, _, t in sorted(full + left + right)]
    out: list[str] = []
    bands = [-1.0] + sorted(y for y, _, _ in full) + [2.0]
    for a, b in zip(bands, bands[1:]):
        out += [t for y, _, t in sorted(left) if a < y <= b]
        out += [t for y, _, t in sorted(right) if a < y <= b]
        out += [t for y, _, t in full if y == b]
    return out


def read_pages(doc: "pymupdf.Document", page_numbers: list[int]) -> dict[int, list[str]]:
    """OCR the given pages (1-based). Returns {page: lines}; empty when the helper is missing or fails."""
    cmd = command()
    if not cmd or not page_numbers:
        return {}
    with tempfile.TemporaryDirectory(prefix="agri-ocr-") as tmp:
        files: dict[str, int] = {}
        for number in page_numbers:
            pix = doc[number - 1].get_pixmap(dpi=DPI, annots=False)
            path = os.path.join(tmp, f"p{number:04d}.png")
            pix.save(path)
            files[path] = number
        try:
            done = subprocess.run([cmd, *files], capture_output=True, text=True, check=False,
                                  timeout=TIMEOUT_PER_PAGE * len(files) + 30)
        except (OSError, subprocess.TimeoutExpired):
            return {}
        out: dict[int, list[str]] = {}
        for raw in done.stdout.splitlines():
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            number = files.get(row.get("file", ""))
            if number is not None:
                out[number] = reading_order(row.get("lines", []))
        return out
