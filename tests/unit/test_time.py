"""Tests for time utilities."""

from datetime import datetime, timedelta

from tracelens.utils.time import format_duration, parse_since


class TestParseSince:
    def test_hours_ago(self):
        result = parse_since("2 hours ago")
        expected = datetime.now() - timedelta(hours=2)
        assert abs((result - expected).total_seconds()) < 2

    def test_minutes_ago(self):
        result = parse_since("30 minutes ago")
        expected = datetime.now() - timedelta(minutes=30)
        assert abs((result - expected).total_seconds()) < 2

    def test_short_form(self):
        result = parse_since("6h")
        expected = datetime.now() - timedelta(hours=6)
        assert abs((result - expected).total_seconds()) < 2

    def test_iso_format(self):
        result = parse_since("2026-04-01T14:00:00")
        assert result.year == 2026
        assert result.month == 4

    def test_default_fallback(self):
        result = parse_since("garbage")
        expected = datetime.now() - timedelta(hours=6)
        assert abs((result - expected).total_seconds()) < 2


class TestFormatDuration:
    def test_seconds(self):
        assert format_duration(45) == "45s"

    def test_minutes(self):
        assert format_duration(150) == "2.5m"

    def test_hours(self):
        assert format_duration(7200) == "2.0h"

    def test_days(self):
        assert format_duration(172800) == "2.0d"
