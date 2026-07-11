"""
Shared rendering helpers used by more than one handler.

Keeping these here avoids duplicating message-building logic between
start_handler.py and callback_handler.py (e.g. both need to be able to show
the main menu / welcome screen).
"""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from database.db_manager import db
from keyboards.user_keyboards import build_force_join_keyboard, build_main_menu_keyboard
from services.force_join_service import get_missing_channels
from utils.helpers import build_ban_message
from utils.logger import get_logger

logger = get_logger(__name__)


async def send_or_edit(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    text: str,
    reply_markup=None,
    parse_mode: str = "HTML",
) -> None:
    """
    Prefer editing the existing message (keeps chats clean) and fall back to
    sending a new one when editing isn't possible (e.g. coming from a plain
    text command rather than a callback query).
    """
    if update.callback_query is not None:
        try:
            await update.callback_query.edit_message_text(
                text=text, reply_markup=reply_markup, parse_mode=parse_mode
            )
            return
        except Exception:  # noqa: BLE001
            # Message might be identical, or too old to edit — fall through.
            pass

    chat_id = update.effective_chat.id
    await context.bot.send_message(
        chat_id=chat_id, text=text, reply_markup=reply_markup, parse_mode=parse_mode
    )


async def show_ban_screen(update: Update, context: ContextTypes.DEFAULT_TYPE, reason: str | None) -> None:
    template = await db.get_ban_message_template()
    contact = await db.get_contact_info()
    text = build_ban_message(template, contact)
    if reason:
        text += f"\n\nReason: {reason}"
    await send_or_edit(update, context, text)


async def show_force_join_screen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    channels = await db.get_force_join_channels()
    from config.constants import CB_CHECK_JOIN

    text = (
        "🔒 <b>Access Restricted</b>\n\n"
        "To use this bot, please join all the required channels below, "
        "then press <b>I've Joined</b>."
    )
    await send_or_edit(
        update, context, text, reply_markup=build_force_join_keyboard(channels, CB_CHECK_JOIN)
    )


async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    welcome_message = await db.get_welcome_message()
    platform_status = await db.get_all_platform_statuses()
    await send_or_edit(
        update, context, welcome_message, reply_markup=build_main_menu_keyboard(platform_status)
    )


async def gate_and_show_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """
    Run the full ban-check -> force-join-check -> welcome-screen pipeline.
    Returns True if the user is allowed to proceed (i.e. main menu was shown
    or will be shown by the caller), False if access was blocked.
    """
    user = update.effective_user
    if user is None:
        return False

    if await db.is_banned(user.id):
        reason = await db.get_ban_reason(user.id)
        await show_ban_screen(update, context, reason)
        return False

    if await db.get_force_join_enabled():
        missing = await get_missing_channels(context.bot, user.id)
        if missing:
            await show_force_join_screen(update, context)
            return False

    await show_main_menu(update, context)
    return True
