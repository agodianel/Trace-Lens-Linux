"""AI provider abstraction."""

from __future__ import annotations

from tracelens.ai.base import AIProvider


def get_ai_provider() -> AIProvider:
    """Return the appropriate AI provider based on current settings."""
    from tracelens.config import get_ai_settings

    ai = get_ai_settings()
    if ai.enabled and ai.provider != "none":
        if ai.provider == "anthropic":
            from tracelens.ai.anthropic_provider import AnthropicProvider

            provider = AnthropicProvider()
            if provider.is_available():
                return provider

    from tracelens.ai.disabled_provider import DisabledProvider

    return DisabledProvider()
