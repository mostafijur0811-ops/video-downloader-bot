"""Periodic background task that sweeps orphaned temp files."""

from __future__ import annotations

import asyncio

from services.cleanup_service import sweep_orphaned_files
from utils.logger import get_logger

logger = get_logger(__name__)

_SWEEP_INTERVAL_SECONDS = 900  # 15 minutes


async def run_cleanup_worker(stop_event: asyncio.Event) -> None:
    """Run forever (until stop_event is set), sweeping orphaned files periodically."""
    logger.info("Cleanup worker started.")
    while not stop_event.is_set():
        try:
            await asyncio.to_thread(sweep_orphaned_files)
        except Exception:  # noqa: BLE001
            logger.exception("Cleanup worker encountered an error.")
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=_SWEEP_INTERVAL_SECONDS)
        except asyncio.TimeoutError:
            continue
    logger.info("Cleanup worker stopped.")
