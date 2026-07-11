"""Inline keyboards shown to regular (non-admin) users."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from config.constants import (
    CB_CANCEL,
    CB_CONTACT,
    CB_DONATE,
    CB_HELP,
    CB_HOME,
    CB_PLATFORM_PREFIX,
    CB_STATS_ME,
    PLATFORM_ICONS,
    PLATFORM_LABELS,
    SUPPORTED_PLATFORMS,
)


def build_main_menu_keyboard(platform_status: dict[str, bool]) -> InlineKeyboardMarkup:
    """Main menu: one button per platform (showing enabled/disabled state) + info row."""
    rows: list[list[InlineKeyboardButton]] = []
    for platform in SUPPORTED_PLATFORMS:
        enabled = platform_status.get(platform, True)
        icon = PLATFORM_ICONS[platform] if enabled else "🚫"
        label = PLATFORM_LABELS[platform]
        rows.append(
            [InlineKeyboardButton(f"{icon} {label}", callback_data=f"{CB_PLATFORM_PREFIX}{platform}")]
        )

    rows.append(
        [
            InlineKeyboardButton("❓ Help", callback_data=CB_HELP),
            InlineKeyboardButton("📊 My Stats", callback_data=CB_STATS_ME),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton("📩 Contact", callback_data=CB_CONTACT),
            InlineKeyboardButton("☕ Donate", callback_data=CB_DONATE),
        ]
    )
    return InlineKeyboardMarkup(rows)


def build_cancel_keyboard() -> InlineKeyboardMarkup:
    """Shown while the bot is waiting for the user to send a URL."""
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("❌ Cancel", callback_data=CB_CANCEL)]]
    )


def build_back_home_keyboard() -> InlineKeyboardMarkup:
    """Simple footer keyboard for info screens (Help, Contact, Donate, Stats)."""
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("🏠 Main Menu", callback_data=CB_HOME)]]
    )


def build_force_join_keyboard(channels: list, check_callback: str) -> InlineKeyboardMarkup:
    """One button per required channel plus an 'I've Joined' verification button."""
    rows: list[list[InlineKeyboardButton]] = []
    for channel in channels:
        display_name = channel["display_name"] or channel["channel_id"]
        channel_id = channel["channel_id"]
        if str(channel_id).startswith("@"):
            url = f"https://t.me/{str(channel_id)[1:]}"
            rows.append([InlineKeyboardButton(f"📢 {display_name}", url=url)])
        else:
            rows.append([InlineKeyboardButton(f"📢 {display_name}", callback_data="noop")])

    rows.append([InlineKeyboardButton("✅ I've Joined", callback_data=check_callback)])
    return InlineKeyboardMarkup(rows)


def build_quality_keyboard(qualities: list[str]) -> InlineKeyboardMarkup:
    """Quality-selection keyboard built from a list of available format labels."""
    from config.constants import CB_QUALITY_PREFIX, CB_CANCEL

    rows = [
        [InlineKeyboardButton(q, callback_data=f"{CB_QUALITY_PREFIX}{q}")]
        for q in qualities
    ]
    rows.append([InlineKeyboardButton("❌ Cancel", callback_data=CB_CANCEL)])
    return InlineKeyboardMarkup(rows)


def build_close_keyboard() -> InlineKeyboardMarkup:
    from config.constants import CB_CLOSE

    return InlineKeyboardMarkup([[InlineKeyboardButton("✖️ Close", callback_data=CB_CLOSE)]])
