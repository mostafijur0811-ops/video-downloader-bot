"""Global error handler — catches every unhandled exception in the bot."""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from database.db_manager import db
from utils.logger import get_logger

logger = get_logger(__name__)


async def global_error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Log every unhandled exception and, where possible, notify the user with a
    generic, non-technical message (internal exception details are never
    exposed to end users).
    """
    error = context.error
    logger.error("Unhandled exception while processing update: %s", error, exc_info=error)

    user_id = None
    chat_id = None
    if isinstance(update, Update):
        if update.effective_user:
            user_id = update.effective_user.id
        if update.effective_chat:
            chat_id = update.effective_chat.id

    try:
        await db.log_error(user_id, context="global_error_handler", error_message=str(error))
    except Exception:  # noqa: BLE001
        logger.exception("Failed to write error log to database.")

    if chat_id is not None:
        try:
            await context.bot.send_message(
                chat_id=chat_id,
                text="⚠️ Something went wrong while processing your request. Please try again.",
            )
        except Exception:  # noqa: BLE001
            logger.exception("Failed to notify user about error.")
