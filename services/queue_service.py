"""
Download Queue Service.

Ensures the bot can serve many users at once without overwhelming the
machine (yt-dlp downloads are CPU/network heavy). A bounded `asyncio`
semaphore limits how many downloads run concurrently; any additional
requests simply wait their turn without blocking the Telegram event loop or
other unrelated bot activity (menus, admin panel, etc. remain fully
responsive while downloads are queued).
"""

from __future__ import annotations

import asyncio

from config.constants import QUEUE_MAX_CONCURRENT_DOWNLOADS
from utils.logger import get_logger

logger = get_logger(__name__)

_semaphore = asyncio.Semaphore(QUEUE_MAX_CONCURRENT_DOWNLOADS)
_active_count = 0
_lock = asyncio.Lock()


async def get_active_count() -> int:
    async with _lock:
        return _active_count


class DownloadSlot:
    """Async context manager that reserves a slot in the download queue."""

    async def __aenter__(self) -> "DownloadSlot":
        global _active_count
        waiting = _semaphore.locked()
        if waiting:
            logger.info("Download queue is full — request is waiting for a free slot.")
        await _semaphore.acquire()
        async with _lock:
            _active_count += 1
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        global _active_count
        async with _lock:
            _active_count -= 1
        _semaphore.release()


def acquire_slot() -> DownloadSlot:
    """Usage: `async with acquire_slot(): ...` to run inside the download queue."""
    return DownloadSlot()
