"""Plain text report generator."""

from __future__ import annotations

from tracelens.schemas.case import CaseMetadata
from tracelens.schemas.findings import DiagnosisResult


def generate_text(
    metadata: CaseMetadata,
    result: DiagnosisResult,
    system_snapshot: dict | None = None,
) -> str:
    lines = []

    lines.append("=" * 60)
    lines.append(f"TRACELENS REPORT — {metadata.case_id}")
    lines.append("=" * 60)
    lines.append(f"Host: {metadata.hostname}")
    lines.append(f"Kernel: {metadata.kernel}")
    lines.append(f"Status: {result.overall_severity.value.upper()}")
    lines.append(f"Summary: {result.summary}")
    lines.append("")

    if result.findings:
        lines.append("-" * 40)
        lines.append("FINDINGS")
        lines.append("-" * 40)
        for i, f in enumerate(result.findings, 1):
            sev_marker = {"critical": "[CRIT]", "warning": "[WARN]", "info": "[INFO]", "ok": "[ OK ]"}
            lines.append(f"\n{i}. {sev_marker.get(f.severity.value, '[???]')} {f.title}")
            lines.append(f"   {f.summary}")
            if f.evidence:
                for ev in f.evidence:
                    lines.append(f"   - {ev}")
            if f.recommended_commands:
                lines.append("   Commands:")
                for cmd in f.recommended_commands:
                    lines.append(f"     $ {cmd}")
    else:
        lines.append("No significant issues detected.")

    lines.append("")
    lines.append("=" * 60)

    return "\n".join(lines)
