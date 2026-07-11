"""
Force-Join verification service.

Checks whether a user has joined every channel the admin has configured as
mandatory. Assumes the bot has already been made an administrator of each
required channel (required for `get_chat_member` to work reliably on
private channels).
"""

from __future__ import annotations

from telegram import Bot
from telegram.error import TelegramError

from database.db_manager import db
from utils.logger import get_logger

logger = get_logger(__name__)

_NOT_MEMBER_STATUSES = {"left", "kicked"}


async def get_missing_channels(bot: Bot, user_id: int) -> list:
    """Return the list of required-channel DB rows the user has NOT joined."""
    channels = await db.get_force_join_channels()
    if not channels:
        return []

    missing = []
    for channel in channels:
        channel_id = channel["channel_id"]
        try:
            member = await bot.get_chat_member(chat_id=channel_id, user_id=user_id)
            if member.status in _NOT_MEMBER_STATUSES:
                missing.append(channel)
        except TelegramError as exc:
            logger.warning(
                "Could not verify membership for user %s in channel %s: %s",
                user_id,
                channel_id,
                exc,
            )
            # If we can't verify (e.g. bot not admin there), fail safe by
            # treating the channel as not-joined so the admin notices the
            # misconfiguration via user reports rather than silently
            # bypassing force-join.
            missing.append(channel)
    return missing


async def user_has_joined_all(bot: Bot, user_id: int) -> bool:
    missing = await get_missing_channels(bot, user_id)
    return len(missing) == 0
