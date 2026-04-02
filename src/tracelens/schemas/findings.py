"""Diagnosis finding schemas."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Severity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"
    OK = "ok"


class Finding(BaseModel):
    title: str
    severity: Severity = Severity.INFO
    summary: str = ""
    evidence: list[str] = Field(default_factory=list)
    affected_components: list[str] = Field(default_factory=list)
    confidence: float = 0.5  # 0.0–1.0
    recommended_commands: list[str] = Field(default_factory=list)
    pattern: str = ""  # e.g. "restart-loop", "oom-kill", "disk-full"


class DiagnosisResult(BaseModel):
    findings: list[Finding] = Field(default_factory=list)
    overall_severity: Severity = Severity.OK
    summary: str = ""
    ai_summary: str | None = None
    ai_root_causes: list[str] = Field(default_factory=list)
    ai_next_steps: list[str] = Field(default_factory=list)

    def max_severity(self) -> Severity:
        order = [Severity.CRITICAL, Severity.WARNING, Severity.INFO, Severity.OK]
        for sev in order:
            if any(f.severity == sev for f in self.findings):
                return sev
        return Severity.OK
