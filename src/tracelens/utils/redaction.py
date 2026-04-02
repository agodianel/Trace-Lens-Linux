"""Sensitive data redaction utilities."""

from __future__ import annotations

import re

_PATTERNS = [
    (re.compile(r"password\s*[:=]\s*\S+", re.IGNORECASE), "password=***REDACTED***"),
    (re.compile(r"apikey\s*[:=]\s*\S+", re.IGNORECASE), "apikey=***REDACTED***"),
    (re.compile(r"api_key\s*[:=]\s*\S+", re.IGNORECASE), "api_key=***REDACTED***"),
    (re.compile(r"token\s*[:=]\s*\S+", re.IGNORECASE), "token=***REDACTED***"),
    (re.compile(r"secret\s*[:=]\s*\S+", re.IGNORECASE), "secret=***REDACTED***"),
]


def redact_text(text: str) -> str:
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text
