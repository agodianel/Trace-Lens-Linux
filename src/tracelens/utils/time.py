"""Time parsing utilities."""

from __future__ import annotations

import re
from datetime import datetime, timedelta


def parse_since(since: str) -> datetime:
    since = since.strip().lower()
    m = re.match(r"(\d+)\s*(hour|hr|h|minute|min|m|day|d|second|sec|s)s?\s*ago", since)
    if m:
        value = int(m.group(1))
        unit = m.group(2)
        if unit in ("hour", "hr", "h"):
            delta = timedelta(hours=value)
        elif unit in ("minute", "min", "m"):
            delta = timedelta(minutes=value)
        elif unit in ("day", "d"):
            delta = timedelta(days=value)
        elif unit in ("second", "sec", "s"):
            delta = timedelta(seconds=value)
        else:
            delta = timedelta(hours=1)
        return datetime.now() - delta

    m = re.match(r"(\d+)(h|m|d|s)", since)
    if m:
        value = int(m.group(1))
        unit = m.group(2)
        mapping = {"h": "hours", "m": "minutes", "d": "days", "s": "seconds"}
        return datetime.now() - timedelta(**{mapping[unit]: value})

    try:
        return datetime.fromisoformat(since)
    except ValueError:
        return datetime.now() - timedelta(hours=6)


def format_duration(seconds: float) -> str:
    if seconds < 60:
        return f"{seconds:.0f}s"
    if seconds < 3600:
        return f"{seconds / 60:.1f}m"
    if seconds < 86400:
        return f"{seconds / 3600:.1f}h"
    return f"{seconds / 86400:.1f}d"
