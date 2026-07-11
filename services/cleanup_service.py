"""
Cleanup Service.

Responsible for removing temporary downloaded files after they have been
uploaded to the user (or after a failure), and for periodically sweeping the
temp folder in case any files are ever orphaned (e.g. the bot crashed mid
upload).
"""

from __future__ import annotations

import time

from config.settings import settings
from utils.file_utils import safe_delete_file
from utils.logger import get_logger

logger = get_logger(__name__)

_ORPHAN_MAX_AGE_SECONDS = 3600  # 1 hour


def cleanup_file(path) -> None:
    """Delete a single temporary file immediately after use."""
    safe_delete_file(path)


def sweep_orphaned_files() -> int:
    """Delete any temp files older than the max age. Returns count removed."""
    removed = 0
    now = time.time()
    if not settings.temp_folder.exists():
        return 0

    for file_path in settings.temp_folder.iterdir():
        if not file_path.is_file():
            continue
        try:
            age = now - file_path.stat().st_mtime
            if age > _ORPHAN_MAX_AGE_SECONDS:
                file_path.unlink()
                removed += 1
        except OSError as exc:
            logger.warning("Failed to sweep orphaned file %s: %s", file_path, exc)

    if removed:
        logger.info("Cleanup worker removed %d orphaned temp file(s).", removed)
    return removed
