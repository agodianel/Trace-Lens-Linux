"""Base AI provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from tracelens.schemas.findings import DiagnosisResult


class AIProvider(ABC):
    @abstractmethod
    def summarize_incident(self, result: DiagnosisResult, context: str = "") -> str:
        ...

    @abstractmethod
    def suggest_root_causes(self, result: DiagnosisResult) -> list[str]:
        ...

    @abstractmethod
    def suggest_next_steps(self, result: DiagnosisResult) -> list[str]:
        ...

    @abstractmethod
    def is_available(self) -> bool:
        ...
