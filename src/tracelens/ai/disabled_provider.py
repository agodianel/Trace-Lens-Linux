"""Disabled AI provider — returns empty/noop results."""

from __future__ import annotations

from tracelens.ai.base import AIProvider
from tracelens.schemas.findings import DiagnosisResult


class DisabledProvider(AIProvider):
    def summarize_incident(self, result: DiagnosisResult, context: str = "") -> str:
        return ""

    def suggest_root_causes(self, result: DiagnosisResult) -> list[str]:
        return []

    def suggest_next_steps(self, result: DiagnosisResult) -> list[str]:
        return []

    def is_available(self) -> bool:
        return False
