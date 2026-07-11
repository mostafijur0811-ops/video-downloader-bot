"""
Download Flow — orchestrates the full life cycle of a single download
request: fetching metadata, asking for quality, running the download inside
the queue, uploading the result to the user, logging, and cleaning up.

This module intentionally sits above `services/download_service.py` and
`services/queue_service.py`, wiring them together with Telegram-specific
concerns (sending messages, editing progress, uploading files). Keeping this
separate from the raw services keeps those services reusable and testable
without a Telegram context.
"""

from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from config.constants import STATE_AWAITING_URL, STATE_PENDING_VIDEO_INFO, STATE_SELECTED_PLATFORM
from database.db_manager import db
from keyboards.user_keyboards import build_quality_keyboard
from services import cooldown_service, queue_service
from services.cleanup_service import cleanup_file
from services.download_service import DownloadError, download_video, fetch_video_info
from utils.file_utils import human_readable_size
from utils.logger import get_logger
from utils.time_utils import format_duration

logger = get_logger(__name__)


async def begin_download_flow(
    update: Update, context: ContextTypes.DEFAULT_TYPE, platform: str, url: str
) -> None:
    """Called once a valid, platform-matching URL has been received."""
    user_id = update.effective_user.id

    on_cooldown, remaining = await cooldown_service.is_on_cooldown(user_id)
    if on_cooldown:
        await update.message.reply_text(
            f"⏱ Please wait {int(remaining)} more second(s) before requesting another download."
        )
        return

    status_message = await update.message.reply_text("🔎 Fetching video information, please wait...")

    try:
        info = await fetch_video_info(url)
    except DownloadError as exc:
        await status_message.edit_text(f"❌ {exc}")
        await db.log_download(user_id, platform, url, status="failed")
        return

    context.user_data[STATE_PENDING_VIDEO_INFO] = {"url": url, "platform": platform, "title": info.title}
    context.user_data["state"] = "awaiting_quality"

    duration_text = format_duration(info.duration) if info.duration else "Unknown"
    caption = (
        f"🎬 <b>{info.title}</b>\n"
        f"👤 Uploader: {info.uploader or 'Unknown'}\n"
        f"⏱ Duration: {duration_text}\n\n"
        f"Select a quality to download:"
    )
    await status_message.edit_text(
        caption, reply_markup=build_quality_keyboard(info.formats), parse_mode="HTML"
    )


async def process_quality_selection(
    update: Update, context: ContextTypes.DEFAULT_TYPE, quality: str
) -> None:
    """Called from the callback handler once the user taps a quality button."""
    query = update.callback_query
    pending = context.user_data.get(STATE_PENDING_VIDEO_INFO)
    if not pending:
        await query.edit_message_text("This download session has expired. Please start again with /start.")
        return

    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    url = pending["url"]
    platform = pending["platform"]
    title = pending["title"]

    cooldown_service.register_request(user_id)
    context.user_data.pop(STATE_PENDING_VIDEO_INFO, None)
    context.user_data.pop("state", None)
    context.user_data.pop(STATE_SELECTED_PLATFORM, None)

    await query.edit_message_text("⏳ Your download has been queued and will start shortly...")

    file_path = None
    try:
        async with queue_service.acquire_slot():
            await query.edit_message_text(f"⬇️ Downloading <b>{title}</b>...", parse_mode="HTML")
            result = await download_video(url, quality=quality, title_hint=title)
            file_path = result.file_path

            await query.edit_message_text(
                f"⬆️ Uploading <b>{result.title}</b> "
                f"({human_readable_size(result.file_size)})...",
                parse_mode="HTML",
            )
            with open(file_path, "rb") as video_file:
                await context.bot.send_video(
                    chat_id=chat_id,
                    video=video_file,
                    caption=f"✅ {result.title}",
                    supports_streaming=True,
                    read_timeout=120,
                    write_timeout=120,
                    connect_timeout=60,
                )

            await db.increment_user_downloads(user_id)
            await db.log_download(user_id, platform, url, status="success", file_size=result.file_size)
            await query.edit_message_text("✅ Download complete! Sent above.")

    except DownloadError as exc:
        await db.log_download(user_id, platform, url, status="failed")
        await query.edit_message_text(f"❌ {exc}")
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error during download/upload for user %s", user_id)
        await db.log_error(user_id, context="process_quality_selection", error_message=str(exc))
        await db.log_download(user_id, platform, url, status="failed")
        await query.edit_message_text("❌ An unexpected error occurred. Please try again later.")
    finally:
        if file_path is not None:
            cleanup_file(file_path)
