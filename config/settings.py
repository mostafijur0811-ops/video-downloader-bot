"""
Permanent configuration management for ALL1 Video Downloader Bot.

This module loads immutable, deployment-level configuration from environment
variables (or a `.env` file). These values are NOT editable from inside the
bot at runtime -- for admin-editable values see `database/db_manager.py`
which manages the `settings` table in SQLite instead.

Design goals:
    * Single source of truth for permanent configuration.
    * Fails fast (with a clear error) if BOT_TOKEN is missing.
    * Automatically creates required runtime folders.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load variables from a .env file if present (does not override real env vars)
load_dotenv()


def _get_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Immutable application settings loaded once at startup."""

    bot_token: str
    default_admin_id: int
    default_admin_username: str

    project_root: Path
    database_path: Path
    download_folder: Path
    temp_folder: Path
    log_folder: Path

    max_upload_size_mb: int
    log_level: str

    def ensure_folders(self) -> None:
        """Create every required runtime folder if it does not already exist."""
        for folder in (
            self.download_folder,
            self.temp_folder,
            self.log_folder,
            self.database_path.parent,
        ):
            folder.mkdir(parents=True, exist_ok=True)

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


def _build_settings() -> Settings:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token or bot_token == "your_bot_token_here":
        raise RuntimeError(
            "BOT_TOKEN is missing or not configured.\n"
            "Please copy '.env.example' to '.env' and set a valid BOT_TOKEN "
            "obtained from @BotFather on Telegram."
        )

    project_root = Path(__file__).resolve().parent.parent

    database_path = Path(os.getenv("DATABASE_PATH", "database/bot_database.db"))
    if not database_path.is_absolute():
        database_path = project_root / database_path

    download_folder = Path(os.getenv("DOWNLOAD_FOLDER", "downloads"))
    if not download_folder.is_absolute():
        download_folder = project_root / download_folder

    temp_folder = Path(os.getenv("TEMP_FOLDER", "temp"))
    if not temp_folder.is_absolute():
        temp_folder = project_root / temp_folder

    log_folder = Path(os.getenv("LOG_FOLDER", "logs"))
    if not log_folder.is_absolute():
        log_folder = project_root / log_folder

    settings = Settings(
        bot_token=bot_token,
        default_admin_id=_get_int("DEFAULT_ADMIN_ID", 0),
        default_admin_username=os.getenv("DEFAULT_ADMIN_USERNAME", "").strip(),
        project_root=project_root,
        database_path=database_path,
        download_folder=download_folder,
        temp_folder=temp_folder,
        log_folder=log_folder,
        max_upload_size_mb=_get_int("MAX_UPLOAD_SIZE_MB", 50),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
    )
    settings.ensure_folders()
    return settings


# Singleton instance used across the whole project.
settings = _build_settings()
