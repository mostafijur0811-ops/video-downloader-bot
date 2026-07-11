"""
Message Handler.

Handles every incoming non-command message:
    * URLs sent while a platform is selected and the bot is awaiting a link.
    * Free-text input requested by the Admin Panel (broadcast text, ban
      reasons, welcome message edits, etc).
    * Rejection of unsupported content types (stickers, photos, voice,
      documents) sent while the bot is waiting for a URL.
"""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from config.constants import (
    STATE_AWAITING_ADD_ADMIN,
    STATE_AWAITING_BAN_ID,
    STATE_AWAITING_BAN_REASON,
    STATE_AWAITING_BROADCAST,
    STATE_AWAITING_CONTACT_INFO,
    STATE_AWAITING_COOLDOWN,
    STATE_AWAITING_DONATE_INFO,
    STATE_AWAITING_FORCEJOIN_CHANNEL,
    STATE_AWAITING_REMOVE_ADMIN,
    STATE_AWAITING_UNBAN_ID,
    STATE_AWAITING_URL,
    STATE_AWAITING_WELCOME_MSG,
    STATE_SELECTED_PLATFORM,
)
from database.db_manager import db
from handlers import admin_handler
from handlers.common import gate_and_show_entry, send_or_edit
from handlers.download_flow import begin_download_flow
from keyboards.user_keyboards import build_back_home_keyboard
from utils.logger import get_logger
from utils.validators import is_valid_url, url_matches_platform

logger = get_logger(__name__)

_UNSUPPORTED_CONTENT_MESSAGE = (
    "⚠️ Unsupported content. Please send a valid video URL as plain text."
)

# Admin conversation states are routed to their dedicated handlers.
_ADMIN_STATE_HANDLERS = {
    STATE_AWAITING_BROADCAST: "handle_broadcast_text",
    STATE_AWAITING_BAN_ID: "handle_ban_id_text",
    STATE_AWAITING_BAN_REASON: "handle_ban_reason_text",
    STATE_AWAITING_UNBAN_ID: "handle_unban_id_text",
    STATE_AWAITING_ADD_ADMIN: "handle_add_admin_text",
    STATE_AWAITING_REMOVE_ADMIN: "handle_remove_admin_text",
    STATE_AWAITING_WELCOME_MSG: "handle_welcome_text",
    STATE_AWAITING_CONTACT_INFO: "handle_contact_text",
    STATE_AWAITING_DONATE_INFO: "handle_donate_text",
    STATE_AWAITING_COOLDOWN: "handle_cooldown_text",
    STATE_AWAITING_FORCEJOIN_CHANNEL: "handle_forcejoin_channel_text",
}


async def _reject_if_banned(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user = update.effective_user
    if user and await db.is_banned(user.id):
        await gate_and_show_entry(update, context)
        return True
    return False


async def text_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Route incoming plain-text messages based on current conversation state."""
    if await _reject_if_banned(update, context):
        return

    text = (update.message.text or "").strip()
    if not text:
        await update.message.reply_text(_UNSUPPORTED_CONTENT_MESSAGE)
        return

    state = context.user_data.get("state")

    # --- Admin free-text states take priority ---
    if state in _ADMIN_STATE_HANDLERS:
        handler_name = _ADMIN_STATE_HANDLERS[state]
        handler_fn = getattr(admin_handler, handler_name)
        await handler_fn(update, context, text)
        return

    # --- Waiting for a video URL ---
    if state == STATE_AWAITING_URL:
        await _handle_url_input(update, context, text)
        return

    # --- No active state: gently guide the user back to the main menu ---
    await send_or_edit(
        update,
        context,
        "Please choose a platform from the main menu first.",
        reply_markup=build_back_home_keyboard(),
    )


async def _handle_url_input(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    platform = context.user_data.get(STATE_SELECTED_PLATFORM)
    if not platform:
        await send_or_edit(
            update, context, "Please choose a platform first.", reply_markup=build_back_home_keyboard()
        )
        return

    if not is_valid_url(text):
        await update.message.reply_text(
            "⚠️ That doesn't look like a valid URL. Please send a full video link "
            "starting with http:// or https://"
        )
        return

    if not url_matches_platform(text, platform):
        await update.message.reply_text(
            f"⚠️ This URL does not match the selected platform. "
            f"Please send a valid link for the platform you chose, or press Cancel."
        )
        return

    await begin_download_flow(update, context, platform=platform, url=text)


async def reject_unsupported_content(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles stickers, photos, voice notes, and documents sent to the bot."""
    if await _reject_if_banned(update, context):
        return

    state = context.user_data.get("state")
    if state == STATE_AWAITING_URL:
        await update.message.reply_text(_UNSUPPORTED_CONTENT_MESSAGE)
    else:
        await update.message.reply_text(
            "Please use the menu buttons to interact with this bot."
        )
