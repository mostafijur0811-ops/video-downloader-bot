"""Miscellaneous reusable helper functions shared across the project."""

from __future__ import annotations

from html import escape
from typing import Iterable


def escape_html(text: str) -> str:
    """Escape text for safe inclusion in an HTML-parse-mode Telegram message."""
    if text is None:
        return ""
    return escape(str(text), quote=False)


def chunk_list(items: list, size: int) -> Iterable[list]:
    """Yield successive chunks of `size` items from `items`."""
    for i in range(0, len(items), size):
        yield items[i : i + size]


def format_user_mention(user_id: int, first_name: str) -> str:
    """Build an HTML mention link for a user, safe against injection."""
    return f'<a href="tg://user?id={user_id}">{escape_html(first_name)}</a>'


def build_ban_message(template: str, contact: str) -> str:
    """Fill the {contact} placeholder inside a ban-message template."""
    try:
        return template.format(contact=contact)
    except (KeyError, IndexError):
        return template
