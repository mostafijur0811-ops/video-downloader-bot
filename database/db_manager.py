"""
Database Manager for ALL1 Video Downloader Bot.

Responsibilities:
    * Own the single async SQLite connection pool (via aiosqlite).
    * Automatically create every required table on first startup.
    * Insert default settings/admin rows when the database is empty.
    * Expose small, reusable, parameterized-query helper methods for every
      other part of the application (users, bans, admins, settings,
      platforms, force-join channels, stats, download logs, error logs).

No other module should write raw SQL against the database file -- always go
through `DatabaseManager` so that query logic is centralized and reusable.
"""

from __future__ import annotations

import json
from typing import Any, Optional

import aiosqlite

from config.constants import (
    DEFAULT_BAN_MESSAGE,
    DEFAULT_CONTACT_INFO,
    DEFAULT_COOLDOWN_SECONDS,
    DEFAULT_DONATE_INFO,
    DEFAULT_WELCOME_MESSAGE,
    SETTING_BAN_MESSAGE,
    SETTING_CONTACT_INFO,
    SETTING_COOLDOWN_SECONDS,
    SETTING_DONATE_INFO,
    SETTING_FORCE_JOIN_ENABLED,
    SETTING_WELCOME_MESSAGE,
    SUPPORTED_PLATFORMS,
)
from config.settings import settings
from utils.logger import get_logger
from utils.time_utils import utc_now_iso

logger = get_logger(__name__)

_SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        chat_id INTEGER NOT NULL,
        username TEXT,
        first_name TEXT,
        joined_at TEXT NOT NULL,
        last_active_at TEXT NOT NULL,
        total_downloads INTEGER NOT NULL DEFAULT 0,
        last_download_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS banned_users (
        user_id INTEGER PRIMARY KEY,
        reason TEXT,
        banned_at TEXT NOT NULL,
        banned_by INTEGER
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS admins (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        added_at TEXT NOT NULL,
        added_by INTEGER
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS platforms (
        platform_key TEXT PRIMARY KEY,
        display_name TEXT NOT NULL,
        enabled INTEGER NOT NULL DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS force_join_channels (
        channel_id TEXT PRIMARY KEY,
        display_name TEXT,
        added_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS download_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        platform TEXT NOT NULL,
        url TEXT NOT NULL,
        status TEXT NOT NULL,
        file_size INTEGER,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS error_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        context TEXT,
        error_message TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS bot_statistics (
        key TEXT PRIMARY KEY,
        value INTEGER NOT NULL DEFAULT 0
    )
    """,
]

_INDEX_STATEMENTS = [
    "CREATE INDEX IF NOT EXISTS idx_download_logs_user ON download_logs(user_id)",
    "CREATE INDEX IF NOT EXISTS idx_download_logs_platform ON download_logs(platform)",
    "CREATE INDEX IF NOT EXISTS idx_error_logs_user ON error_logs(user_id)",
]


class DatabaseManager:
    """Async wrapper around the bot's single SQLite database file."""

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._connection: Optional[aiosqlite.Connection] = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    async def connect(self) -> None:
        """Open the database connection and initialize schema + defaults."""
        self._connection = await aiosqlite.connect(self._db_path)
        self._connection.row_factory = aiosqlite.Row
        await self._connection.execute("PRAGMA journal_mode=WAL")
        await self._connection.execute("PRAGMA foreign_keys=ON")
        await self._create_schema()
        await self._insert_defaults()
        logger.info("Database connected and initialized at %s", self._db_path)

    async def close(self) -> None:
        if self._connection is not None:
            await self._connection.close()
            self._connection = None
            logger.info("Database connection closed.")

    @property
    def conn(self) -> aiosqlite.Connection:
        if self._connection is None:
            raise RuntimeError("Database is not connected. Call connect() first.")
        return self._connection

    async def _create_schema(self) -> None:
        try:
            for statement in _SCHEMA_STATEMENTS:
                await self.conn.execute(statement)
            for statement in _INDEX_STATEMENTS:
                await self.conn.execute(statement)
            await self.conn.commit()
        except aiosqlite.Error as exc:
            logger.error("Failed to create database schema: %s", exc)
            raise

    async def _insert_defaults(self) -> None:
        """Populate default settings, platforms, and the default admin."""
        try:
            defaults = {
                SETTING_WELCOME_MESSAGE: DEFAULT_WELCOME_MESSAGE,
                SETTING_CONTACT_INFO: DEFAULT_CONTACT_INFO,
                SETTING_DONATE_INFO: DEFAULT_DONATE_INFO,
                SETTING_COOLDOWN_SECONDS: str(DEFAULT_COOLDOWN_SECONDS),
                SETTING_FORCE_JOIN_ENABLED: "0",
                SETTING_BAN_MESSAGE: DEFAULT_BAN_MESSAGE,
            }
            for key, value in defaults.items():
                await self.conn.execute(
                    "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                    (key, value),
                )

            for platform in SUPPORTED_PLATFORMS:
                await self.conn.execute(
                    "INSERT OR IGNORE INTO platforms (platform_key, display_name, enabled) "
                    "VALUES (?, ?, 1)",
                    (platform, platform.capitalize()),
                )

            for stat_key in ("total_downloads", "total_users", "total_errors"):
                await self.conn.execute(
                    "INSERT OR IGNORE INTO bot_statistics (key, value) VALUES (?, 0)",
                    (stat_key,),
                )

            if settings.default_admin_id:
                await self.conn.execute(
                    "INSERT OR IGNORE INTO admins (user_id, username, added_at, added_by) "
                    "VALUES (?, ?, ?, NULL)",
                    (
                        settings.default_admin_id,
                        settings.default_admin_username,
                        utc_now_iso(),
                    ),
                )

            await self.conn.commit()
        except aiosqlite.Error as exc:
            logger.error("Failed to insert default database values: %s", exc)
            raise

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    async def get_user(self, user_id: int) -> Optional[aiosqlite.Row]:
        cursor = await self.conn.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        )
        return await cursor.fetchone()

    async def upsert_user(
        self, user_id: int, chat_id: int, username: Optional[str], first_name: Optional[str]
    ) -> bool:
        """Insert a new user or update last_active_at. Returns True if newly created."""
        now = utc_now_iso()
        existing = await self.get_user(user_id)
        if existing is None:
            await self.conn.execute(
                "INSERT INTO users (user_id, chat_id, username, first_name, joined_at, "
                "last_active_at, total_downloads) VALUES (?, ?, ?, ?, ?, ?, 0)",
                (user_id, chat_id, username, first_name, now, now),
            )
            await self.increment_statistic("total_users")
            await self.conn.commit()
            return True

        await self.conn.execute(
            "UPDATE users SET chat_id = ?, username = ?, first_name = ?, last_active_at = ? "
            "WHERE user_id = ?",
            (chat_id, username, first_name, now, user_id),
        )
        await self.conn.commit()
        return False

    async def touch_user_activity(self, user_id: int) -> None:
        await self.conn.execute(
            "UPDATE users SET last_active_at = ? WHERE user_id = ?",
            (utc_now_iso(), user_id),
        )
        await self.conn.commit()

    async def increment_user_downloads(self, user_id: int) -> None:
        await self.conn.execute(
            "UPDATE users SET total_downloads = total_downloads + 1, last_download_at = ? "
            "WHERE user_id = ?",
            (utc_now_iso(), user_id),
        )
        await self.conn.commit()

    async def get_total_users(self) -> int:
        cursor = await self.conn.execute("SELECT COUNT(*) as cnt FROM users")
        row = await cursor.fetchone()
        return int(row["cnt"]) if row else 0

    async def get_all_user_chat_ids(self) -> list[int]:
        cursor = await self.conn.execute("SELECT chat_id FROM users")
        rows = await cursor.fetchall()
        return [int(r["chat_id"]) for r in rows]

    # ------------------------------------------------------------------
    # Ban system
    # ------------------------------------------------------------------
    async def is_banned(self, user_id: int) -> bool:
        cursor = await self.conn.execute(
            "SELECT 1 FROM banned_users WHERE user_id = ?", (user_id,)
        )
        return (await cursor.fetchone()) is not None

    async def ban_user(self, user_id: int, reason: str, banned_by: int) -> None:
        await self.conn.execute(
            "INSERT OR REPLACE INTO banned_users (user_id, reason, banned_at, banned_by) "
            "VALUES (?, ?, ?, ?)",
            (user_id, reason, utc_now_iso(), banned_by),
        )
        await self.conn.commit()

    async def unban_user(self, user_id: int) -> bool:
        cursor = await self.conn.execute(
            "DELETE FROM banned_users WHERE user_id = ?", (user_id,)
        )
        await self.conn.commit()
        return cursor.rowcount > 0

    async def get_ban_reason(self, user_id: int) -> Optional[str]:
        cursor = await self.conn.execute(
            "SELECT reason FROM banned_users WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return row["reason"] if row else None

    # ------------------------------------------------------------------
    # Admins
    # ------------------------------------------------------------------
    async def is_admin(self, user_id: int) -> bool:
        cursor = await self.conn.execute(
            "SELECT 1 FROM admins WHERE user_id = ?", (user_id,)
        )
        return (await cursor.fetchone()) is not None

    async def add_admin(self, user_id: int, username: Optional[str], added_by: int) -> None:
        await self.conn.execute(
            "INSERT OR IGNORE INTO admins (user_id, username, added_at, added_by) "
            "VALUES (?, ?, ?, ?)",
            (user_id, username, utc_now_iso(), added_by),
        )
        await self.conn.commit()

    async def remove_admin(self, user_id: int) -> bool:
        cursor = await self.conn.execute(
            "DELETE FROM admins WHERE user_id = ?", (user_id,)
        )
        await self.conn.commit()
        return cursor.rowcount > 0

    async def get_all_admins(self) -> list[aiosqlite.Row]:
        cursor = await self.conn.execute("SELECT * FROM admins ORDER BY added_at ASC")
        return await cursor.fetchall()

    # ------------------------------------------------------------------
    # Settings (generic key/value editable configuration)
    # ------------------------------------------------------------------
    async def get_setting(self, key: str, default: str = "") -> str:
        cursor = await self.conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        )
        row = await cursor.fetchone()
        return row["value"] if row and row["value"] is not None else default

    async def set_setting(self, key: str, value: str) -> None:
        await self.conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        await self.conn.commit()

    async def get_welcome_message(self) -> str:
        return await self.get_setting(SETTING_WELCOME_MESSAGE, DEFAULT_WELCOME_MESSAGE)

    async def set_welcome_message(self, message: str) -> None:
        await self.set_setting(SETTING_WELCOME_MESSAGE, message)

    async def get_contact_info(self) -> str:
        return await self.get_setting(SETTING_CONTACT_INFO, DEFAULT_CONTACT_INFO)

    async def set_contact_info(self, info: str) -> None:
        await self.set_setting(SETTING_CONTACT_INFO, info)

    async def get_donate_info(self) -> str:
        return await self.get_setting(SETTING_DONATE_INFO, DEFAULT_DONATE_INFO)

    async def set_donate_info(self, info: str) -> None:
        await self.set_setting(SETTING_DONATE_INFO, info)

    async def get_cooldown_seconds(self) -> int:
        value = await self.get_setting(SETTING_COOLDOWN_SECONDS, str(DEFAULT_COOLDOWN_SECONDS))
        try:
            return int(value)
        except ValueError:
            return DEFAULT_COOLDOWN_SECONDS

    async def set_cooldown_seconds(self, seconds: int) -> None:
        await self.set_setting(SETTING_COOLDOWN_SECONDS, str(seconds))

    async def get_force_join_enabled(self) -> bool:
        value = await self.get_setting(SETTING_FORCE_JOIN_ENABLED, "0")
        return value == "1"

    async def set_force_join_enabled(self, enabled: bool) -> None:
        await self.set_setting(SETTING_FORCE_JOIN_ENABLED, "1" if enabled else "0")

    async def get_ban_message_template(self) -> str:
        return await self.get_setting(SETTING_BAN_MESSAGE, DEFAULT_BAN_MESSAGE)

    # ------------------------------------------------------------------
    # Platforms
    # ------------------------------------------------------------------
    async def is_platform_enabled(self, platform_key: str) -> bool:
        cursor = await self.conn.execute(
            "SELECT enabled FROM platforms WHERE platform_key = ?", (platform_key,)
        )
        row = await cursor.fetchone()
        return bool(row["enabled"]) if row else True

    async def set_platform_enabled(self, platform_key: str, enabled: bool) -> None:
        await self.conn.execute(
            "UPDATE platforms SET enabled = ? WHERE platform_key = ?",
            (1 if enabled else 0, platform_key),
        )
        await self.conn.commit()

    async def get_all_platform_statuses(self) -> dict[str, bool]:
        cursor = await self.conn.execute("SELECT platform_key, enabled FROM platforms")
        rows = await cursor.fetchall()
        return {row["platform_key"]: bool(row["enabled"]) for row in rows}

    # ------------------------------------------------------------------
    # Force-join channels
    # ------------------------------------------------------------------
    async def add_force_join_channel(self, channel_id: str, display_name: Optional[str]) -> None:
        await self.conn.execute(
            "INSERT OR REPLACE INTO force_join_channels (channel_id, display_name, added_at) "
            "VALUES (?, ?, ?)",
            (channel_id, display_name or channel_id, utc_now_iso()),
        )
        await self.conn.commit()

    async def remove_force_join_channel(self, channel_id: str) -> bool:
        cursor = await self.conn.execute(
            "DELETE FROM force_join_channels WHERE channel_id = ?", (channel_id,)
        )
        await self.conn.commit()
        return cursor.rowcount > 0

    async def get_force_join_channels(self) -> list[aiosqlite.Row]:
        cursor = await self.conn.execute(
            "SELECT * FROM force_join_channels ORDER BY added_at ASC"
        )
        return await cursor.fetchall()

    # ------------------------------------------------------------------
    # Download logs & statistics
    # ------------------------------------------------------------------
    async def log_download(
        self, user_id: int, platform: str, url: str, status: str, file_size: int = 0
    ) -> None:
        await self.conn.execute(
            "INSERT INTO download_logs (user_id, platform, url, status, file_size, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, platform, url, status, file_size, utc_now_iso()),
        )
        if status == "success":
            await self.increment_statistic("total_downloads")
        await self.conn.commit()

    async def log_error(self, user_id: Optional[int], context: str, error_message: str) -> None:
        await self.conn.execute(
            "INSERT INTO error_logs (user_id, context, error_message, created_at) "
            "VALUES (?, ?, ?, ?)",
            (user_id, context, error_message[:2000], utc_now_iso()),
        )
        await self.increment_statistic("total_errors")
        await self.conn.commit()

    async def increment_statistic(self, key: str, amount: int = 1) -> None:
        await self.conn.execute(
            "INSERT INTO bot_statistics (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = value + excluded.value",
            (key, amount),
        )
        await self.conn.commit()

    async def get_statistic(self, key: str) -> int:
        cursor = await self.conn.execute(
            "SELECT value FROM bot_statistics WHERE key = ?", (key,)
        )
        row = await cursor.fetchone()
        return int(row["value"]) if row else 0

    async def get_full_statistics(self) -> dict[str, Any]:
        """Aggregate statistics used by the admin statistics panel."""
        total_users = await self.get_total_users()
        total_downloads = await self.get_statistic("total_downloads")
        total_errors = await self.get_statistic("total_errors")
        cursor = await self.conn.execute("SELECT COUNT(*) as cnt FROM banned_users")
        banned_row = await cursor.fetchone()

        cursor = await self.conn.execute(
            "SELECT platform, COUNT(*) as cnt FROM download_logs "
            "WHERE status = 'success' GROUP BY platform"
        )
        platform_rows = await cursor.fetchall()
        per_platform = {row["platform"]: row["cnt"] for row in platform_rows}

        return {
            "total_users": total_users,
            "total_downloads": total_downloads,
            "total_errors": total_errors,
            "banned_users": int(banned_row["cnt"]) if banned_row else 0,
            "per_platform": per_platform,
        }


# Singleton database manager instance used across the whole project.
db = DatabaseManager(str(settings.database_path))
