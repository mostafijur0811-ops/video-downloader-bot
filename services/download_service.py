"""
Download Service — the core video-download engine.

Wraps `yt-dlp` (the only download engine used by this project, per project
requirements) and exposes a clean async API. `yt-dlp` itself is synchronous,
so every call is offloaded to a thread executor via `asyncio.to_thread` so
the Telegram event loop is never blocked, allowing multiple users to
download concurrently.

This module has a single responsibility: talk to yt-dlp and return results.
It knows nothing about Telegram, the database, or the queue — those live in
their own modules, which keeps this service reusable and easy to test.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yt_dlp

from config.settings import settings
from utils.file_utils import generate_unique_filename, sanitize_filename
from utils.logger import get_logger

logger = get_logger(__name__)


class DownloadError(Exception):
    """Raised when a video cannot be fetched or downloaded."""


@dataclass
class VideoInfo:
    title: str
    duration: Optional[int]
    uploader: Optional[str]
    thumbnail: Optional[str]
    formats: list[str]


@dataclass
class DownloadResult:
    file_path: Path
    title: str
    duration: Optional[int]
    file_size: int


def _base_ydl_opts() -> dict:
    return {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "nocheckcertificate": True,
        "ignoreerrors": False,
        "socket_timeout": 30,
        "retries": 3,
    }


def _extract_info_sync(url: str) -> dict:
    opts = _base_ydl_opts()
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.extract_info(url, download=False)


async def fetch_video_info(url: str) -> VideoInfo:
    """Fetch metadata for a URL without downloading it."""
    try:
        info = await asyncio.to_thread(_extract_info_sync, url)
    except yt_dlp.utils.DownloadError as exc:
        logger.warning("yt-dlp failed to extract info for %s: %s", url, exc)
        raise DownloadError("This video could not be found or is unavailable.") from exc
    except Exception as exc:  # noqa: BLE001 - convert any unexpected error safely
        logger.exception("Unexpected error extracting info for %s", url)
        raise DownloadError("Something went wrong while reading this video.") from exc

    if info is None:
        raise DownloadError("This video could not be found or is unavailable.")

    formats = []
    for fmt in info.get("formats", []) or []:
        height = fmt.get("height")
        if height and f"{height}p" not in formats:
            formats.append(f"{height}p")
    formats = sorted(set(formats), key=lambda x: int(x.rstrip("p")), reverse=True)[:5]
    if not formats:
        formats = ["best"]

    return VideoInfo(
        title=info.get("title") or "Untitled video",
        duration=info.get("duration"),
        uploader=info.get("uploader"),
        thumbnail=info.get("thumbnail"),
        formats=formats,
    )


def _download_sync(url: str, output_template: str, quality: Optional[str]) -> dict:
    opts = _base_ydl_opts()
    opts["outtmpl"] = output_template

    if quality and quality != "best" and quality.endswith("p"):
        height = quality.rstrip("p")
        opts["format"] = (
            f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
            f"best[height<={height}][ext=mp4]/best[height<={height}]"
        )
    else:
        opts["format"] = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"

    opts["merge_output_format"] = "mp4"

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        return {"info": info, "filename": filename}


async def download_video(
    url: str, quality: Optional[str] = None, title_hint: str = "video"
) -> DownloadResult:
    """Download a video with yt-dlp and return the resulting local file path."""
    unique_name = generate_unique_filename(sanitize_filename(title_hint))
    output_path = settings.temp_folder / unique_name
    # yt-dlp appends/normalizes the extension itself via outtmpl.
    output_template = str(output_path.with_suffix("")) + ".%(ext)s"

    try:
        result = await asyncio.to_thread(_download_sync, url, output_template, quality)
    except yt_dlp.utils.DownloadError as exc:
        logger.warning("yt-dlp download failed for %s: %s", url, exc)
        raise DownloadError("Failed to download this video. It may be private or removed.") from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error downloading %s", url)
        raise DownloadError("An unexpected error occurred while downloading this video.") from exc

    file_path = Path(result["filename"])
    if not file_path.exists():
        # yt-dlp may have merged into a different final extension (e.g. .mkv -> .mp4)
        candidate = file_path.with_suffix(".mp4")
        if candidate.exists():
            file_path = candidate
        else:
            raise DownloadError("Download finished but the output file could not be located.")

    info = result["info"]
    file_size = file_path.stat().st_size

    if file_size > settings.max_upload_size_bytes:
        file_path.unlink(missing_ok=True)
        raise DownloadError(
            f"This video is too large to send via Telegram "
            f"(limit: {settings.max_upload_size_mb}MB)."
        )

    return DownloadResult(
        file_path=file_path,
        title=info.get("title") or title_hint,
        duration=info.get("duration"),
        file_size=file_size,
    )
