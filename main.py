"""
ALL1 Video Downloader Bot — Application Entrypoint.

Wires together configuration, the database, all Telegram handlers, and the
background workers, then starts polling for updates.

Run with:
    python main.py
"""

from __future__ import annotations

import asyncio
import signal

from telegram import Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from config.settings import settings
from database.db_manager import db
from handlers.admin_handler import admin_command
from handlers.callback_handler import callback_query_router
from handlers.error_handler import global_error_handler
from handlers.message_handler import reject_unsupported_content, text_message_handler
from handlers.start_handler import start_command
from utils.logger import get_logger
from workers.cleanup_worker import run_cleanup_worker

logger = get_logger(__name__)

_stop_event: asyncio.Event | None = None
_worker_task: asyncio.Task | None = None


async def _post_init(application: Application) -> None:
    """Runs once, after the Application is built but before polling starts."""
    await db.connect()
    logger.info("ALL1 Video Downloader Bot is starting up...")

    global _stop_event, _worker_task
    _stop_event = asyncio.Event()
    _worker_task = asyncio.create_task(run_cleanup_worker(_stop_event))


async def _post_shutdown(application: Application) -> None:
    """Runs once during graceful shutdown."""
    logger.info("Shutting down ALL1 Video Downloader Bot...")
    if _stop_event is not None:
        _stop_event.set()
    if _worker_task is not None:
        try:
            await asyncio.wait_for(_worker_task, timeout=10)
        except asyncio.TimeoutError:
            _worker_task.cancel()
    await db.close()
    logger.info("Shutdown complete. Goodbye!")


def build_application() -> Application:
    """Construct and configure the python-telegram-bot Application."""
    application = (
        Application.builder()
        .token(settings.bot_token)
        .post_init(_post_init)
        .post_shutdown(_post_shutdown)
        .build()
    )

    # --- Commands ---
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("admin", admin_command))

    # --- Callback queries (inline buttons) ---
    application.add_handler(CallbackQueryHandler(callback_query_router))

    # --- Text messages (URLs, admin text input) ---
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message_handler))

    # --- Rejected content types ---
    application.add_handler(
        MessageHandler(
            filters.Sticker.ALL | filters.PHOTO | filters.VOICE | filters.Document.ALL,
            reject_unsupported_content,
        )
    )

    # --- Global error handler ---
    application.add_error_handler(global_error_handler)

    return application


def main() -> None:
    """Application entrypoint."""
    application = build_application()
    logger.info("Bot polling starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES, close_loop=False)


if __name__ == "__main__":
    main()
