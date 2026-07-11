"""
Admin Handler.

Implements the full Admin Panel: statistics, broadcast, platform toggling,
ban/unban, admin management, editable settings (welcome/contact/donate/
cooldown), and force-join channel management.

Authorization: every entry point here assumes the caller has already been
verified as an admin (see `callback_handler.route_admin_callback` guard and
the `/admin` command below).
"""

from __future__ import annotations

import asyncio

from telegram import Update
from telegram.ext import ContextTypes

from config.constants import (
    CB_ADMIN_ADD_ADMIN,
    CB_ADMIN_ADMINS,
    CB_ADMIN_BACK,
    CB_ADMIN_BAN,
    CB_ADMIN_BROADCAST,
    CB_ADMIN_FORCEJOIN,
    CB_ADMIN_FORCEJOIN_ADD,
    CB_ADMIN_FORCEJOIN_REMOVE_PREFIX,
    CB_ADMIN_FORCEJOIN_TOGGLE,
    CB_ADMIN_PANEL,
    CB_ADMIN_PLATFORMS,
    CB_ADMIN_REMOVE_ADMIN,
    CB_ADMIN_SET_CONTACT,
    CB_ADMIN_SET_COOLDOWN,
    CB_ADMIN_SET_DONATE,
    CB_ADMIN_SET_WELCOME,
    CB_ADMIN_SETTINGS,
    CB_ADMIN_STATS,
    CB_ADMIN_TOGGLE_PLATFORM_PREFIX,
    CB_ADMIN_UNBAN,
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
    STATE_AWAITING_WELCOME_MSG,
)
from database.db_manager import db
from handlers.common import send_or_edit
from keyboards.admin_keyboards import (
    build_admin_back_keyboard,
    build_admin_panel_keyboard,
    build_admins_menu_keyboard,
    build_force_join_menu_keyboard,
    build_platform_management_keyboard,
    build_settings_menu_keyboard,
)
from services.platform_service import toggle_platform
from utils.logger import get_logger
from utils.validators import (
    is_valid_channel_reference,
    is_valid_cooldown_value,
    is_valid_telegram_user_id,
    sanitize_text,
)

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------
async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handler for the /admin command."""
    user = update.effective_user
    if not user or not await db.is_admin(user.id):
        await update.message.reply_text("⛔ You are not authorized to use this command.")
        return
    context.user_data.clear()
    await update.message.reply_text(
        "🛠 <b>Admin Panel</b>\n\nSelect an option below.",
        reply_markup=build_admin_panel_keyboard(),
        parse_mode="HTML",
    )


async def route_admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str) -> None:
    """Central router for every `admin:*` callback_data value."""
    if data == CB_ADMIN_PANEL or data == CB_ADMIN_BACK:
        context.user_data.pop("state", None)
        await send_or_edit(
            update, context, "🛠 <b>Admin Panel</b>\n\nSelect an option below.",
            reply_markup=build_admin_panel_keyboard(),
        )
        return

    if data == CB_ADMIN_STATS:
        await _show_statistics(update, context)
        return

    if data == CB_ADMIN_BROADCAST:
        context.user_data["state"] = STATE_AWAITING_BROADCAST
        await send_or_edit(
            update, context,
            "📢 Send the message you want to broadcast to all users.",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data == CB_ADMIN_PLATFORMS:
        statuses = await db.get_all_platform_statuses()
        await send_or_edit(
            update, context, "🎛 <b>Platform Management</b>\n\nTap a platform to toggle it.",
            reply_markup=build_platform_management_keyboard(statuses),
        )
        return

    if data.startswith(CB_ADMIN_TOGGLE_PLATFORM_PREFIX):
        platform = data[len(CB_ADMIN_TOGGLE_PLATFORM_PREFIX):]
        await toggle_platform(platform)
        statuses = await db.get_all_platform_statuses()
        await send_or_edit(
            update, context, "🎛 <b>Platform Management</b>\n\nTap a platform to toggle it.",
            reply_markup=build_platform_management_keyboard(statuses),
        )
        return

    if data == CB_ADMIN_SETTINGS:
        await send_or_edit(
            update, context, "⚙️ <b>Bot Settings</b>\n\nSelect a setting to edit.",
            reply_markup=build_settings_menu_keyboard(),
        )
        return

    if data == CB_ADMIN_SET_WELCOME:
        context.user_data["state"] = STATE_AWAITING_WELCOME_MSG
        await send_or_edit(
            update, context,
            "✏️ Send the new welcome message (HTML formatting supported).",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data == CB_ADMIN_SET_CONTACT:
        context.user_data["state"] = STATE_AWAITING_CONTACT_INFO
        await send_or_edit(
            update, context, "📩 Send the new contact information text.",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data == CB_ADMIN_SET_DONATE:
        context.user_data["state"] = STATE_AWAITING_DONATE_INFO
        await send_or_edit(
            update, context, "☕ Send the new donation information text.",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data == CB_ADMIN_SET_COOLDOWN:
        context.user_data["state"] = STATE_AWAITING_COOLDOWN
        current = await db.get_cooldown_seconds()
        await send_or_edit(
            update, context,
            f"⏱ Current cooldown: {current} seconds.\nSend a new value (0-86400 seconds).",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data == CB_ADMIN_BAN:
        context.user_data["state"] = STATE_AWAITING_BAN_ID
        await send_or_edit(
            update, context, "🚫 Send the numeric Telegram user ID to ban.",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data == CB_ADMIN_UNBAN:
        context.user_data["state"] = STATE_AWAITING_UNBAN_ID
        await send_or_edit(
            update, context, "✅ Send the numeric Telegram user ID to unban.",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data == CB_ADMIN_ADMINS:
        admins = await db.get_all_admins()
        lines = "\n".join(f"• {a['user_id']} (@{a['username'] or 'unknown'})" for a in admins)
        await send_or_edit(
            update, context, f"👮 <b>Current Admins</b>\n\n{lines or 'None'}",
            reply_markup=build_admins_menu_keyboard(),
        )
        return

    if data == CB_ADMIN_ADD_ADMIN:
        context.user_data["state"] = STATE_AWAITING_ADD_ADMIN
        await send_or_edit(
            update, context, "➕ Send the numeric Telegram user ID to grant admin access.",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data == CB_ADMIN_REMOVE_ADMIN:
        context.user_data["state"] = STATE_AWAITING_REMOVE_ADMIN
        await send_or_edit(
            update, context, "➖ Send the numeric Telegram user ID to revoke admin access.",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data == CB_ADMIN_FORCEJOIN:
        await _show_force_join_menu(update, context)
        return

    if data == CB_ADMIN_FORCEJOIN_TOGGLE:
        current = await db.get_force_join_enabled()
        await db.set_force_join_enabled(not current)
        await _show_force_join_menu(update, context)
        return

    if data == CB_ADMIN_FORCEJOIN_ADD:
        context.user_data["state"] = STATE_AWAITING_FORCEJOIN_CHANNEL
        await send_or_edit(
            update, context,
            "➕ Send the channel to require, as @channelusername or -100xxxxxxxxxx.\n\n"
            "⚠️ The bot must already be an administrator of that channel.",
            reply_markup=build_admin_back_keyboard(),
        )
        return

    if data.startswith(CB_ADMIN_FORCEJOIN_REMOVE_PREFIX):
        channel_id = data[len(CB_ADMIN_FORCEJOIN_REMOVE_PREFIX):]
        await db.remove_force_join_channel(channel_id)
        await _show_force_join_menu(update, context)
        return

    logger.warning("Unhandled admin callback_data: %s", data)


# ---------------------------------------------------------------------------
# Rendering helpers
# ---------------------------------------------------------------------------
async def _show_statistics(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    stats = await db.get_full_statistics()
    per_platform = stats["per_platform"] or {}
    platform_lines = "\n".join(f"  • {k.capitalize()}: {v}" for k, v in per_platform.items()) or "  None yet"
    text = (
        "📊 <b>Bot Statistics</b>\n\n"
        f"👥 Total users: <b>{stats['total_users']}</b>\n"
        f"⬇️ Total downloads: <b>{stats['total_downloads']}</b>\n"
        f"🚫 Banned users: <b>{stats['banned_users']}</b>\n"
        f"⚠️ Total errors: <b>{stats['total_errors']}</b>\n\n"
        f"Downloads by platform:\n{platform_lines}"
    )
    await send_or_edit(update, context, text, reply_markup=build_admin_back_keyboard())


async def _show_force_join_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    channels = await db.get_force_join_channels()
    enabled = await db.get_force_join_enabled()
    status = "🟢 Enabled" if enabled else "🔴 Disabled"
    text = f"🔒 <b>Force Join Settings</b>\n\nStatus: {status}\nRequired channels: {len(channels)}"
    await send_or_edit(update, context, text, reply_markup=build_force_join_menu_keyboard(channels, enabled))


# ---------------------------------------------------------------------------
# Text-input state handlers (called from handlers/message_handler.py)
# ---------------------------------------------------------------------------
async def handle_broadcast_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    context.user_data.pop("state", None)
    message = sanitize_text(text)
    chat_ids = await db.get_all_user_chat_ids()
    await update.message.reply_text(f"📢 Broadcasting to {len(chat_ids)} user(s)...")

    sent, failed = 0, 0
    for chat_id in chat_ids:
        try:
            await context.bot.send_message(chat_id=chat_id, text=message)
            sent += 1
        except Exception:  # noqa: BLE001
            failed += 1
        await asyncio.sleep(0.05)  # gentle rate limiting to avoid Telegram flood limits

    await update.message.reply_text(
        f"✅ Broadcast complete.\nSent: {sent}\nFailed: {failed}",
        reply_markup=build_admin_back_keyboard(),
    )


async def handle_ban_id_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    if not is_valid_telegram_user_id(text):
        await update.message.reply_text("⚠️ Invalid user ID. Please send a numeric Telegram user ID.")
        return
    context.user_data["ban_target_id"] = int(text.strip())
    context.user_data["state"] = STATE_AWAITING_BAN_REASON
    await update.message.reply_text("Now send the reason for the ban.")


async def handle_ban_reason_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    target_id = context.user_data.pop("ban_target_id", None)
    context.user_data.pop("state", None)
    if target_id is None:
        await update.message.reply_text("⚠️ Something went wrong. Please try again.")
        return
    reason = sanitize_text(text, max_length=500)
    await db.ban_user(target_id, reason, banned_by=update.effective_user.id)
    await update.message.reply_text(
        f"✅ User {target_id} has been banned.\nReason: {reason}",
        reply_markup=build_admin_back_keyboard(),
    )


async def handle_unban_id_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    context.user_data.pop("state", None)
    if not is_valid_telegram_user_id(text):
        await update.message.reply_text("⚠️ Invalid user ID. Please send a numeric Telegram user ID.")
        return
    success = await db.unban_user(int(text.strip()))
    message = "✅ User unbanned." if success else "ℹ️ This user was not banned."
    await update.message.reply_text(message, reply_markup=build_admin_back_keyboard())


async def handle_add_admin_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    context.user_data.pop("state", None)
    if not is_valid_telegram_user_id(text):
        await update.message.reply_text("⚠️ Invalid user ID. Please send a numeric Telegram user ID.")
        return
    target_id = int(text.strip())
    await db.add_admin(target_id, username=None, added_by=update.effective_user.id)
    await update.message.reply_text(
        f"✅ User {target_id} is now an admin.", reply_markup=build_admin_back_keyboard()
    )


async def handle_remove_admin_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    context.user_data.pop("state", None)
    if not is_valid_telegram_user_id(text):
        await update.message.reply_text("⚠️ Invalid user ID. Please send a numeric Telegram user ID.")
        return
    success = await db.remove_admin(int(text.strip()))
    message = "✅ Admin access revoked." if success else "ℹ️ This user was not an admin."
    await update.message.reply_text(message, reply_markup=build_admin_back_keyboard())


async def handle_welcome_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    context.user_data.pop("state", None)
    await db.set_welcome_message(sanitize_text(text, max_length=4000))
    await update.message.reply_text("✅ Welcome message updated.", reply_markup=build_admin_back_keyboard())


async def handle_contact_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    context.user_data.pop("state", None)
    await db.set_contact_info(sanitize_text(text, max_length=1000))
    await update.message.reply_text("✅ Contact information updated.", reply_markup=build_admin_back_keyboard())


async def handle_donate_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    context.user_data.pop("state", None)
    await db.set_donate_info(sanitize_text(text, max_length=1000))
    await update.message.reply_text("✅ Donation information updated.", reply_markup=build_admin_back_keyboard())


async def handle_cooldown_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    context.user_data.pop("state", None)
    if not is_valid_cooldown_value(text):
        await update.message.reply_text("⚠️ Invalid value. Please send a number of seconds (0-86400).")
        return
    await db.set_cooldown_seconds(int(text.strip()))
    await update.message.reply_text("✅ Cooldown updated.", reply_markup=build_admin_back_keyboard())


async def handle_forcejoin_channel_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    context.user_data.pop("state", None)
    text = text.strip()
    if not is_valid_channel_reference(text):
        await update.message.reply_text(
            "⚠️ Invalid channel reference. Use @channelusername or -100xxxxxxxxxx."
        )
        return
    await db.add_force_join_channel(text, display_name=text)
    await update.message.reply_text(
        f"✅ Channel {text} added to the required list.", reply_markup=build_admin_back_keyboard()
    )
