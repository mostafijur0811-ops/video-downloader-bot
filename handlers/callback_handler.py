"""
Callback Query Handler.

Every inline-keyboard button press arrives here as a CallbackQuery update.
This module routes each callback_data value to the appropriate piece of
logic. Admin-only callbacks are delegated to `handlers/admin_handler.py`
after an authorization check.
"""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from config.constants import (
    CB_ABOUT,
    CB_CANCEL,
    CB_CHECK_JOIN,
    CB_CLOSE,
    CB_CONTACT,
    CB_DONATE,
    CB_HELP,
    CB_HOME,
    CB_MAIN_MENU,
    CB_PLATFORM_PREFIX,
    CB_QUALITY_PREFIX,
    CB_STATS_ME,
    PLATFORM_LABELS,
    STATE_AWAITING_URL,
    STATE_PENDING_VIDEO_INFO,
    STATE_SELECTED_PLATFORM,
)
from database.db_manager import db
from handlers import admin_handler
from handlers.common import gate_and_show_entry, send_or_edit, show_main_menu
from handlers.download_flow import process_quality_selection
from keyboards.user_keyboards import build_back_home_keyboard, build_cancel_keyboard
from services.force_join_service import user_has_joined_all
from utils.logger import get_logger

logger = get_logger(__name__)


async def callback_query_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = query.data or ""
    await query.answer()

    user = update.effective_user
    if user and await db.is_banned(user.id):
        await gate_and_show_entry(update, context)
        return

    # Admin callbacks are namespaced with "admin:" — delegate immediately.
    if data.startswith("admin:"):
        if not user or not await db.is_admin(user.id):
            await query.answer("⛔ You are not authorized to use this.", show_alert=True)
            return
        await admin_handler.route_admin_callback(update, context, data)
        return

    if data == CB_HOME or data == CB_MAIN_MENU:
        context.user_data.clear()
        await show_main_menu(update, context)
        return

    if data == CB_CANCEL:
        context.user_data.clear()
        await show_main_menu(update, context)
        return

    if data == CB_CLOSE:
        try:
            await query.delete_message()
        except Exception:  # noqa: BLE001
            await query.edit_message_text("Closed.")
        return

    if data == CB_CHECK_JOIN:
        await _handle_check_join(update, context)
        return

    if data.startswith(CB_PLATFORM_PREFIX):
        platform = data[len(CB_PLATFORM_PREFIX):]
        await _handle_platform_selected(update, context, platform)
        return

    if data.startswith(CB_QUALITY_PREFIX):
        quality = data[len(CB_QUALITY_PREFIX):]
        await process_quality_selection(update, context, quality)
        return

    if data == CB_HELP:
        await _handle_help(update, context)
        return

    if data == CB_CONTACT:
        await _handle_contact(update, context)
        return

    if data == CB_DONATE:
        await _handle_donate(update, context)
        return

    if data == CB_STATS_ME:
        await _handle_my_stats(update, context)
        return

    if data == "noop":
        return

    logger.warning("Unhandled callback_data received: %s", data)


async def _handle_check_join(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if await user_has_joined_all(context.bot, user.id):
        await show_main_menu(update, context)
    else:
        await update.callback_query.answer(
            "You must join all required channels before using this bot.", show_alert=True
        )


async def _handle_platform_selected(update: Update, context: ContextTypes.DEFAULT_TYPE, platform: str) -> None:
    if platform not in PLATFORM_LABELS:
        await update.callback_query.answer("Unknown platform.", show_alert=True)
        return

    if not await db.is_platform_enabled(platform):
        await update.callback_query.answer(
            "This platform is currently unavailable. Please try again later.", show_alert=True
        )
        return

    context.user_data.clear()
    context.user_data[STATE_SELECTED_PLATFORM] = platform
    context.user_data["state"] = STATE_AWAITING_URL

    label = PLATFORM_LABELS[platform]
    examples = {
        "youtube": "https://www.youtube.com/watch?v=XXXXXXXXXXX",
        "tiktok": "https://www.tiktok.com/@user/video/1234567890123456789",
        "facebook": "https://www.facebook.com/watch/?v=1234567890123456",
    }
    text = (
        f"📥 <b>{label} Downloader</b>\n\n"
        f"Please send me the video URL you want to download.\n\n"
        f"Example:\n<code>{examples.get(platform, '')}</code>"
    )
    await send_or_edit(update, context, text, reply_markup=build_cancel_keyboard())


async def _handle_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "❓ <b>Help Center</b>\n\n"
        "1. Choose a platform from the main menu (YouTube, TikTok, or Facebook).\n"
        "2. Send the video URL when asked.\n"
        "3. Pick a video quality.\n"
        "4. Wait for the bot to download and send your video.\n\n"
        "If a platform is marked 🚫, it has been temporarily disabled by the administrator."
    )
    await send_or_edit(update, context, text, reply_markup=build_back_home_keyboard())


async def _handle_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    contact = await db.get_contact_info()
    text = f"📩 <b>Contact</b>\n\n{contact}"
    await send_or_edit(update, context, text, reply_markup=build_back_home_keyboard())


async def _handle_donate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    donate = await db.get_donate_info()
    text = f"☕ <b>Support This Project</b>\n\n{donate}"
    await send_or_edit(update, context, text, reply_markup=build_back_home_keyboard())


async def _handle_my_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    row = await db.get_user(user.id)
    total_downloads = row["total_downloads"] if row else 0
    joined_at = row["joined_at"] if row else "Unknown"
    text = (
        "📊 <b>Your Statistics</b>\n\n"
        f"Total downloads: <b>{total_downloads}</b>\n"
        f"Member since: {joined_at[:10] if joined_at != 'Unknown' else joined_at}"
    )
    await send_or_edit(update, context, text, reply_markup=build_back_home_keyboard())
