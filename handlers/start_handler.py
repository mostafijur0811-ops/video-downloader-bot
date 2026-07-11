"""Handler for the /start command — user registration and entry pipeline."""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from database.db_manager import db
from handlers.common import gate_and_show_entry
from utils.logger import get_logger

logger = get_logger(__name__)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Entry point for /start.

    1. Register the user if new, or refresh their last-active timestamp.
    2. Run the ban -> force-join -> welcome pipeline.
    """
    user = update.effective_user
    chat = update.effective_chat
    if user is None or chat is None:
        return

    is_new = await db.upsert_user(
        user_id=user.id, chat_id=chat.id, username=user.username, first_name=user.first_name
    )
    if is_new:
        logger.info("New user registered: %s (%s)", user.id, user.username)

    # Clear any stale conversation state from a previous session.
    context.user_data.clear()

    await gate_and_show_entry(update, context)
