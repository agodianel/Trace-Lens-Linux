"""Anthropic / Claude AI provider."""

from __future__ import annotations

import os

from tracelens.ai.base import AIProvider
from tracelens.schemas.findings import DiagnosisResult


class AnthropicProvider(AIProvider):
    def __init__(self, api_key: str | None = None):
        self._client = None
        self._explicit_key = api_key

    def _get_client(self):
        if self._client is None:
            try:
                import anthropic

                # Priority: explicit key > env var > settings file
                api_key = self._explicit_key or os.environ.get("ANTHROPIC_API_KEY")
                if not api_key:
                    from tracelens.config import get_ai_settings

                    api_key = get_ai_settings().api_key or None
                if not api_key:
                    return None
                self._client = anthropic.Anthropic(api_key=api_key)
            except ImportError:
                return None
        return self._client

    def is_available(self) -> bool:
        return self._get_client() is not None

    def summarize_incident(self, result: DiagnosisResult, context: str = "") -> str:
        client = self._get_client()
        if not client:
            return ""

        findings_text = "\n".join(f"- [{f.severity.value}] {f.title}: {f.summary}" for f in result.findings)

        prompt = f"""Summarize this Linux system incident in 2-3 paragraphs for a technical user.
Be specific about what happened and what the likely causes are.

Findings:
{findings_text}

{f"Additional context: {context}" if context else ""}

Provide a clear, actionable summary. Do not speculate beyond the evidence."""

        try:
            message = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}],
            )
            return message.content[0].text
        except Exception:
            return ""

    def suggest_root_causes(self, result: DiagnosisResult) -> list[str]:
        client = self._get_client()
        if not client:
            return []

        findings_text = "\n".join(
            f"- [{f.severity.value}] {f.title}: {f.summary}\n  Evidence: {'; '.join(f.evidence[:2])}"
            for f in result.findings
        )

        prompt = f"""Based on these Linux diagnostic findings, list the 3 most likely root causes.
Return each as a single concise line.

Findings:
{findings_text}"""

        try:
            message = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}],
            )
            text = message.content[0].text
            return [line.strip().lstrip("0123456789.-) ") for line in text.strip().splitlines() if line.strip()]
        except Exception:
            return []

    def suggest_next_steps(self, result: DiagnosisResult) -> list[str]:
        client = self._get_client()
        if not client:
            return []

        findings_text = "\n".join(f"- {f.title}: {f.summary}" for f in result.findings)

        prompt = f"""Given these Linux diagnostic findings, suggest 3-5 specific next diagnostic commands or actions.
Return each as a single line.

Findings:
{findings_text}"""

        try:
            message = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}],
            )
            text = message.content[0].text
            return [line.strip().lstrip("0123456789.-) ") for line in text.strip().splitlines() if line.strip()]
        except Exception:
            return []
