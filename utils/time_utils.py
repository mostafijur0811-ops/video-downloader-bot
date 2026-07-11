"""Time-related helper functions used across the project."""

from __future__ import annotations

from datetime import datetime, timezone


def utc_now() -> datetime:
    """Return the current UTC time (timezone-aware)."""
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string, suitable for SQLite storage."""
    return utc_now().isoformat()


def parse_iso(value: str) -> datetime:
    """Parse an ISO-8601 timestamp string back into a datetime object."""
    return datetime.fromisoformat(value)


def seconds_between(earlier_iso: str, later: datetime | None = None) -> float:
    """Return the number of seconds elapsed between an ISO timestamp and now."""
    later = later or utc_now()
    earlier = parse_iso(earlier_iso)
    if earlier.tzinfo is None:
        earlier = earlier.replace(tzinfo=timezone.utc)
    return (later - earlier).total_seconds()


def format_duration(seconds: float) -> str:
    """Format a duration in seconds into a short human-readable string."""
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    minutes, secs = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m {secs}s"
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes}m"
