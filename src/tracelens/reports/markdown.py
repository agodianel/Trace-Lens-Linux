"""Markdown report generator."""

from __future__ import annotations

from datetime import datetime

from tracelens.schemas.case import CaseMetadata
from tracelens.schemas.findings import DiagnosisResult


def generate_markdown(
    metadata: CaseMetadata,
    result: DiagnosisResult,
    system_snapshot: dict | None = None,
) -> str:
    lines: list[str] = []

    lines.append(f"# TraceLens Report — {metadata.case_id}")
    lines.append("")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Hostname:** {metadata.hostname}")
    lines.append(f"**Kernel:** {metadata.kernel}")
    lines.append(f"**Distro:** {metadata.distro}")
    if metadata.capture_window_start and metadata.capture_window_end:
        lines.append(f"**Window:** {metadata.capture_window_start} → {metadata.capture_window_end}")
    if metadata.tags:
        lines.append(f"**Tags:** {', '.join(metadata.tags)}")
    lines.append("")

    # Overall severity
    lines.append("## Overall Status")
    lines.append("")
    sev_icon = {"critical": "🔴", "warning": "🟡", "info": "🔵", "ok": "🟢"}
    sev = result.overall_severity.value
    lines.append(f"{sev_icon.get(sev, '•')} **{sev.upper()}** — {result.summary}")
    lines.append("")

    # Findings
    if result.findings:
        lines.append("## Findings")
        lines.append("")

        for i, finding in enumerate(result.findings, 1):
            icon = sev_icon.get(finding.severity.value, "•")
            lines.append(f"### {i}. {icon} {finding.title}")
            lines.append("")
            lines.append(
                f"**Severity:** {finding.severity.value}"
                f" | **Confidence:** {finding.confidence:.0%}"
                f" | **Pattern:** `{finding.pattern}`"
            )
            lines.append("")
            lines.append(finding.summary)
            lines.append("")

            if finding.evidence:
                lines.append("**Evidence:**")
                for ev in finding.evidence:
                    lines.append(f"- {ev}")
                lines.append("")

            if finding.affected_components:
                lines.append(f"**Affected:** {', '.join(finding.affected_components)}")
                lines.append("")

            if finding.recommended_commands:
                lines.append("**Suggested commands:**")
                lines.append("```bash")
                for cmd in finding.recommended_commands:
                    lines.append(cmd)
                lines.append("```")
                lines.append("")
    else:
        lines.append("## Findings")
        lines.append("")
        lines.append("No significant issues detected.")
        lines.append("")

    # System snapshot summary
    if system_snapshot:
        lines.append("## System Snapshot")
        lines.append("")
        res = system_snapshot.get("resources", {})
        if res:
            load_1 = res.get("load_1", 0)
            load_5 = res.get("load_5", 0)
            load_15 = res.get("load_15", 0)
            lines.append(f"- **Load:** {load_1:.1f} / {load_5:.1f} / {load_15:.1f}")
            total_mb = res.get("mem_total_kb", 0) // 1024
            avail_mb = res.get("mem_available_kb", 0) // 1024
            if total_mb:
                lines.append(f"- **Memory:** {avail_mb}MB available of {total_mb}MB")
            if res.get("swap_total_kb", 0):
                swap_used_mb = res.get("swap_used_kb", 0) // 1024
                swap_total_mb = res.get("swap_total_kb", 0) // 1024
                lines.append(f"- **Swap:** {swap_used_mb}MB used of {swap_total_mb}MB")

            filesystems = res.get("filesystems", [])
            if filesystems:
                lines.append("")
                lines.append("| Mount | Used | Total | % |")
                lines.append("|-------|------|-------|---|")
                for fs in filesystems:
                    used = fs.get("used_kb", 0) // 1024
                    total = fs.get("total_kb", 0) // 1024
                    pct = fs.get("use_percent", 0)
                    lines.append(f"| {fs.get('mountpoint', '?')} | {used}MB | {total}MB | {pct:.0f}% |")
            lines.append("")

        procs = system_snapshot.get("top_cpu", [])
        if procs:
            lines.append("### Top CPU Processes")
            lines.append("")
            lines.append("| PID | User | CPU% | MEM% | Command |")
            lines.append("|-----|------|------|------|---------|")
            for p in procs[:10]:
                cmd = p.get("command", "")[:50]
                lines.append(
                    f"| {p.get('pid', '')} | {p.get('user', '')}"
                    f" | {p.get('cpu_percent', 0):.1f}"
                    f" | {p.get('mem_percent', 0):.1f}"
                    f" | `{cmd}` |"
                )
            lines.append("")

    # AI summary
    if result.ai_summary or result.ai_root_causes or result.ai_next_steps:
        lines.append("## AI Insights")
        lines.append("")
        lines.append("> ⚠️ AI output is advisory only. Verify findings against evidence.")
        lines.append("")

        if result.ai_summary:
            lines.append("### Summary")
            lines.append("")
            lines.append(result.ai_summary)
            lines.append("")

        if result.ai_root_causes:
            lines.append("### Likely Root Causes")
            lines.append("")
            for cause in result.ai_root_causes:
                lines.append(f"- {cause}")
            lines.append("")

        if result.ai_next_steps:
            lines.append("### Suggested Next Steps")
            lines.append("")
            for step in result.ai_next_steps:
                lines.append(f"- {step}")
            lines.append("")

    lines.append("---")
    lines.append("*Report generated by TraceLens v0.1.0*")

    return "\n".join(lines)
