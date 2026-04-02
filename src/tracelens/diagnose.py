"""TraceLens diagnose — analyze system or captured case."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel

from tracelens.diagnosis.engine import diagnose_case, diagnose_live
from tracelens.diagnosis.severity import severity_emoji
from tracelens.schemas.findings import DiagnosisResult, Severity
from tracelens.storage import resolve_case, save_findings

console = Console()


def run_diagnose(
    case_id: str | None = None,
    since: str | None = None,
    boot: str | None = None,
    unit: str | None = None,
) -> DiagnosisResult:
    if case_id:
        case_dir = resolve_case(case_id)
        if not case_dir:
            console.print(f"[red]Case not found: {case_id}[/red]")
            raise SystemExit(1)
        console.print(f"[blue]Diagnosing case: {case_dir.name}[/blue]")
        with console.status("Analyzing evidence..."):
            result = diagnose_case(case_dir)
        save_findings(case_dir, result)
    else:
        console.print("[blue]Diagnosing live system...[/blue]")
        with console.status("Collecting and analyzing..."):
            result = diagnose_live(since=since, boot=boot, unit=unit)

    _render_diagnosis(result)
    return result


def _render_diagnosis(result: DiagnosisResult) -> None:
    sev_colors = {
        Severity.CRITICAL: "red",
        Severity.WARNING: "yellow",
        Severity.INFO: "blue",
        Severity.OK: "green",
    }
    color = sev_colors.get(result.overall_severity, "white")

    lines = []
    lines.append(f"[bold]Severity:[/bold] [{color}]{result.overall_severity.value.upper()}[/{color}]")
    lines.append("")

    if result.findings:
        lines.append("[bold]Findings:[/bold]")
        for finding in result.findings:
            emoji = severity_emoji(finding.severity)
            lines.append(f"  {emoji} [bold]{finding.title}[/bold]")
            lines.append(f"    {finding.summary}")
            if finding.evidence:
                for ev in finding.evidence[:3]:
                    lines.append(f"    [dim]{ev}[/dim]")
            lines.append("")

        # Suggested commands
        all_cmds = []
        for f in result.findings:
            all_cmds.extend(f.recommended_commands)
        if all_cmds:
            lines.append("[bold]Suggested commands:[/bold]")
            seen = set()
            for cmd in all_cmds:
                if cmd not in seen:
                    lines.append(f"  [cyan]{cmd}[/cyan]")
                    seen.add(cmd)
    else:
        lines.append("[green]No significant issues detected.[/green]")

    # AI insights
    if result.ai_summary:
        lines.append("")
        lines.append("[bold magenta]AI Analysis:[/bold magenta]")
        lines.append(f"  {result.ai_summary}")

    if result.ai_root_causes:
        lines.append("")
        lines.append("[bold magenta]AI Root Causes:[/bold magenta]")
        for cause in result.ai_root_causes:
            lines.append(f"  • {cause}")

    if result.ai_next_steps:
        lines.append("")
        lines.append("[bold magenta]AI Suggested Next Steps:[/bold magenta]")
        for step in result.ai_next_steps:
            lines.append(f"  → [cyan]{step}[/cyan]")

    if result.ai_summary or result.ai_root_causes or result.ai_next_steps:
        lines.append("")
        lines.append("[dim italic]⚠ AI output is advisory only. Verify against evidence.[/dim italic]")

    console.print(
        Panel(
            "\n".join(lines),
            title="Diagnosis",
            border_style=color,
        )
    )
