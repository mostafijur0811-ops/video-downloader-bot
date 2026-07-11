"""
Cooldown / anti-spam service.

Keeps an in-memory record of each user's last download request time so we
can enforce a configurable cooldown without hitting the database on every
message. The cooldown duration itself is stored in the database and is
editable by admins.
"""

from __future__ import annotations

import time

from database.db_manager import db

# In-memory map of user_id -> last request unix timestamp.
_last_request: dict[int, float] = {}


async def is_on_cooldown(user_id: int) -> tuple[bool, float]:
    """Return (on_cooldown, seconds_remaining)."""
    cooldown_seconds = await db.get_cooldown_seconds()
    if cooldown_seconds <= 0:
        return False, 0.0

    last_time = _last_request.get(user_id)
    if last_time is None:
        return False, 0.0

    elapsed = time.monotonic() - last_time
    remaining = cooldown_seconds - elapsed
    if remaining > 0:
        return True, remaining
    return False, 0.0


def register_request(user_id: int) -> None:
    """Record that a user just started a new download request."""
    _last_request[user_id] = time.monotonic()
