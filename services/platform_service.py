"""Service layer for querying and toggling platform availability."""

from __future__ import annotations

from database.db_manager import db


async def get_platform_status() -> dict[str, bool]:
    """Return {platform_key: enabled} for every supported platform."""
    return await db.get_all_platform_statuses()


async def is_platform_enabled(platform_key: str) -> bool:
    return await db.is_platform_enabled(platform_key)


async def toggle_platform(platform_key: str) -> bool:
    """Flip a platform's enabled state and return the new state."""
    current = await db.is_platform_enabled(platform_key)
    new_state = not current
    await db.set_platform_enabled(platform_key, new_state)
    return new_state
