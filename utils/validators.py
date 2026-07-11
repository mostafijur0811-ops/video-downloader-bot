"""
Input validation utilities.

Every piece of user-supplied data (URLs, admin IDs, free-text settings, etc.)
must be validated with these helpers before it is used or stored.
"""

from __future__ import annotations

import re
from typing import Optional
from urllib.parse import urlparse

from config.constants import MAX_URL_LENGTH, PLATFORM_DOMAINS, SUPPORTED_PLATFORMS

_URL_REGEX = re.compile(
    r"^(https?://)"
    r"([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}"
    r"(:[0-9]+)?"
    r"(/[^\s]*)?$"
)


def is_valid_url(text: str) -> bool:
    """Return True if `text` looks like a well-formed http(s) URL."""
    if not text or not isinstance(text, str):
        return False
    text = text.strip()
    if len(text) == 0 or len(text) > MAX_URL_LENGTH:
        return False
    if not _URL_REGEX.match(text):
        return False
    try:
        parsed = urlparse(text)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except ValueError:
        return False


def detect_platform(url: str) -> Optional[str]:
    """Detect which supported platform a URL belongs to, or None if unsupported."""
    if not is_valid_url(url):
        return None
    try:
        netloc = urlparse(url).netloc.lower()
    except ValueError:
        return None

    for platform in SUPPORTED_PLATFORMS:
        for domain in PLATFORM_DOMAINS[platform]:
            if netloc == domain or netloc.endswith("." + domain):
                return platform
    return None


def url_matches_platform(url: str, platform: str) -> bool:
    """Check whether a URL actually belongs to the platform the user selected."""
    detected = detect_platform(url)
    return detected is not None and detected == platform


def is_valid_telegram_user_id(text: str) -> bool:
    """Validate that text is a plausible numeric Telegram user ID."""
    if not text:
        return False
    text = text.strip()
    return text.isdigit() and 5 <= len(text) <= 15


def is_valid_channel_reference(text: str) -> bool:
    """Validate a channel reference, e.g. @channelname or -1001234567890."""
    if not text:
        return False
    text = text.strip()
    if text.startswith("@"):
        return bool(re.match(r"^@[A-Za-z0-9_]{5,32}$", text))
    if text.startswith("-100"):
        return text[1:].isdigit()
    return False


def sanitize_text(text: str, max_length: int = 4000) -> str:
    """Strip and truncate free-text user input to a safe length."""
    if not text:
        return ""
    cleaned = text.strip()
    return cleaned[:max_length]


def is_valid_cooldown_value(text: str) -> bool:
    """Validate a cooldown value (seconds) supplied by an admin."""
    if not text or not text.strip().isdigit():
        return False
    value = int(text.strip())
    return 0 <= value <= 86400
