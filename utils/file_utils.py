"""File and filesystem helper utilities."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from utils.logger import get_logger

logger = get_logger(__name__)

_UNSAFE_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def sanitize_filename(name: str, max_length: int = 150) -> str:
    """Strip characters that are unsafe for filenames on any major OS."""
    cleaned = _UNSAFE_CHARS.sub("_", name).strip().strip(".")
    if not cleaned:
        cleaned = "video"
    return cleaned[:max_length]


def generate_unique_filename(prefix: str, extension: str = "mp4") -> str:
    """Generate a collision-free filename for a temporary download."""
    unique_id = uuid.uuid4().hex[:12]
    safe_prefix = sanitize_filename(prefix, max_length=60)
    return f"{safe_prefix}_{unique_id}.{extension}"


def human_readable_size(num_bytes: float) -> str:
    """Convert a byte count into a human-readable string (e.g. '12.4 MB')."""
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024.0:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} TB"


def safe_delete_file(path: Path) -> None:
    """Delete a file if it exists, logging (but never raising) on failure."""
    try:
        if path and path.exists() and path.is_file():
            path.unlink()
            logger.debug("Deleted temporary file: %s", path)
    except OSError as exc:
        logger.warning("Failed to delete temporary file %s: %s", path, exc)


def get_file_size(path: Path) -> int:
    """Return the size of a file in bytes, or 0 if it doesn't exist."""
    try:
        return path.stat().st_size if path.exists() else 0
    except OSError:
        return 0
