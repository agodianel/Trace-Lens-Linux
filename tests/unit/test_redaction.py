"""Tests for redaction utilities."""

from tracelens.utils.redaction import redact_text


class TestRedaction:
    def test_redacts_password(self):
        assert "***REDACTED***" in redact_text("password=secret123")

    def test_redacts_api_key(self):
        assert "***REDACTED***" in redact_text("api_key=sk-abc123")

    def test_redacts_token(self):
        assert "***REDACTED***" in redact_text("token=eyJhbGc...")

    def test_leaves_normal_text(self):
        text = "Service started successfully"
        assert redact_text(text) == text
