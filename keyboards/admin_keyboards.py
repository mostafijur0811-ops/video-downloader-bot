"""Inline keyboards used inside the Admin Panel."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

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
    CB_HOME,
    PLATFORM_ICONS,
    PLATFORM_LABELS,
    SUPPORTED_PLATFORMS,
)


def build_admin_panel_keyboard() -> InlineKeyboardMarkup:
    """Top-level admin panel menu."""
    rows = [
        [
            InlineKeyboardButton("📊 Statistics", callback_data=CB_ADMIN_STATS),
            InlineKeyboardButton("📢 Broadcast", callback_data=CB_ADMIN_BROADCAST),
        ],
        [
            InlineKeyboardButton("🎛 Platforms", callback_data=CB_ADMIN_PLATFORMS),
            InlineKeyboardButton("⚙️ Settings", callback_data=CB_ADMIN_SETTINGS),
        ],
        [
            InlineKeyboardButton("🚫 Ban User", callback_data=CB_ADMIN_BAN),
            InlineKeyboardButton("✅ Unban User", callback_data=CB_ADMIN_UNBAN),
        ],
        [InlineKeyboardButton("👮 Admins", callback_data=CB_ADMIN_ADMINS)],
        [InlineKeyboardButton("🔒 Force Join", callback_data=CB_ADMIN_FORCEJOIN)],
        [InlineKeyboardButton("🏠 Main Menu", callback_data=CB_HOME)],
    ]
    return InlineKeyboardMarkup(rows)


def build_admin_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("⬅️ Back to Admin Panel", callback_data=CB_ADMIN_BACK)]]
    )


def build_platform_management_keyboard(platform_status: dict[str, bool]) -> InlineKeyboardMarkup:
    rows = []
    for platform in SUPPORTED_PLATFORMS:
        enabled = platform_status.get(platform, True)
        state_icon = "✅" if enabled else "🚫"
        label = PLATFORM_LABELS[platform]
        rows.append(
            [
                InlineKeyboardButton(
                    f"{state_icon} {PLATFORM_ICONS[platform]} {label}",
                    callback_data=f"{CB_ADMIN_TOGGLE_PLATFORM_PREFIX}{platform}",
                )
            ]
        )
    rows.append([InlineKeyboardButton("⬅️ Back to Admin Panel", callback_data=CB_ADMIN_BACK)])
    return InlineKeyboardMarkup(rows)


def build_settings_menu_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("✏️ Welcome Message", callback_data=CB_ADMIN_SET_WELCOME)],
        [InlineKeyboardButton("📩 Contact Info", callback_data=CB_ADMIN_SET_CONTACT)],
        [InlineKeyboardButton("☕ Donate Info", callback_data=CB_ADMIN_SET_DONATE)],
        [InlineKeyboardButton("⏱ Cooldown Time", callback_data=CB_ADMIN_SET_COOLDOWN)],
        [InlineKeyboardButton("⬅️ Back to Admin Panel", callback_data=CB_ADMIN_BACK)],
    ]
    return InlineKeyboardMarkup(rows)


def build_admins_menu_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("➕ Add Admin", callback_data=CB_ADMIN_ADD_ADMIN)],
        [InlineKeyboardButton("➖ Remove Admin", callback_data=CB_ADMIN_REMOVE_ADMIN)],
        [InlineKeyboardButton("⬅️ Back to Admin Panel", callback_data=CB_ADMIN_BACK)],
    ]
    return InlineKeyboardMarkup(rows)


def build_force_join_menu_keyboard(channels: list, enabled: bool) -> InlineKeyboardMarkup:
    rows = []
    toggle_label = "🔴 Disable Force Join" if enabled else "🟢 Enable Force Join"
    rows.append([InlineKeyboardButton(toggle_label, callback_data=CB_ADMIN_FORCEJOIN_TOGGLE)])
    for channel in channels:
        name = channel["display_name"] or channel["channel_id"]
        rows.append(
            [
                InlineKeyboardButton(
                    f"➖ Remove {name}",
                    callback_data=f"{CB_ADMIN_FORCEJOIN_REMOVE_PREFIX}{channel['channel_id']}",
                )
            ]
        )
    rows.append([InlineKeyboardButton("➕ Add Channel", callback_data=CB_ADMIN_FORCEJOIN_ADD)])
    rows.append([InlineKeyboardButton("⬅️ Back to Admin Panel", callback_data=CB_ADMIN_BACK)])
    return InlineKeyboardMarkup(rows)
