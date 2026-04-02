"""Severity classification utilities."""

from __future__ import annotations

from tracelens.schemas.findings import DiagnosisResult, Severity


def compute_overall_severity(result: DiagnosisResult) -> Severity:
    if not result.findings:
        return Severity.OK

    order = [Severity.CRITICAL, Severity.WARNING, Severity.INFO, Severity.OK]
    for sev in order:
        if any(f.severity == sev for f in result.findings):
            return sev
    return Severity.OK


def severity_emoji(sev: Severity) -> str:
    return {
        Severity.CRITICAL: "[red]✗[/red]",
        Severity.WARNING: "[yellow]⚠[/yellow]",
        Severity.INFO: "[blue]ℹ[/blue]",
        Severity.OK: "[green]✓[/green]",
    }.get(sev, "•")
