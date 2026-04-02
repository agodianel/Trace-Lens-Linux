"""TraceLens diff — compare two cases or boots."""

from __future__ import annotations

import json
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from tracelens.schemas.case import CaseMetadata
from tracelens.schemas.findings import DiagnosisResult
from tracelens.storage import load_case_findings, load_case_metadata, resolve_case

console = Console()


def run_diff(case_a: str, case_b: str) -> None:
    dir_a = resolve_case(case_a)
    dir_b = resolve_case(case_b)

    if not dir_a:
        console.print(f"[red]Case not found: {case_a}[/red]")
        return
    if not dir_b:
        console.print(f"[red]Case not found: {case_b}[/red]")
        return

    meta_a = load_case_metadata(dir_a)
    meta_b = load_case_metadata(dir_b)
    findings_a = load_case_findings(dir_a)
    findings_b = load_case_findings(dir_b)

    console.print(Panel(f"[bold]Comparing:[/bold] {meta_a.case_id} ↔ {meta_b.case_id}", border_style="blue"))

    # Metadata comparison
    table = Table(title="Metadata", show_header=True)
    table.add_column("Field", style="bold")
    table.add_column(meta_a.case_id, style="cyan")
    table.add_column(meta_b.case_id, style="green")

    table.add_row("Hostname", meta_a.hostname, meta_b.hostname)
    table.add_row("Kernel", meta_a.kernel, meta_b.kernel)
    table.add_row("Distro", meta_a.distro, meta_b.distro)
    table.add_row("Created", str(meta_a.created_at), str(meta_b.created_at))
    table.add_row("Tags", ", ".join(meta_a.tags), ", ".join(meta_b.tags))
    console.print(table)

    # Findings diff
    if findings_a and findings_b:
        _diff_findings(meta_a.case_id, findings_a, meta_b.case_id, findings_b)
    elif findings_a:
        console.print(f"\n[yellow]{meta_b.case_id} has no findings. Run 'tracelens diagnose' on it first.[/yellow]")
    elif findings_b:
        console.print(f"\n[yellow]{meta_a.case_id} has no findings. Run 'tracelens diagnose' on it first.[/yellow]")

    # Resource diff
    snap_a = _load_snapshot(dir_a)
    snap_b = _load_snapshot(dir_b)
    if snap_a and snap_b:
        _diff_resources(meta_a.case_id, snap_a, meta_b.case_id, snap_b)

    # Service diff
    svcs_a = _load_services(dir_a)
    svcs_b = _load_services(dir_b)
    if svcs_a is not None and svcs_b is not None:
        _diff_services(meta_a.case_id, svcs_a, meta_b.case_id, svcs_b)


def _diff_findings(id_a: str, fa: DiagnosisResult, id_b: str, fb: DiagnosisResult) -> None:
    console.print()
    table = Table(title="Findings Comparison", show_header=True)
    table.add_column("", style="bold")
    table.add_column(id_a)
    table.add_column(id_b)

    table.add_row("Severity", fa.overall_severity.value, fb.overall_severity.value)
    table.add_row("Finding count", str(len(fa.findings)), str(len(fb.findings)))

    patterns_a = {f.pattern for f in fa.findings}
    patterns_b = {f.pattern for f in fb.findings}
    new_patterns = patterns_b - patterns_a
    resolved = patterns_a - patterns_b
    persistent = patterns_a & patterns_b

    if new_patterns:
        table.add_row("New issues", "", ", ".join(new_patterns))
    if resolved:
        table.add_row("Resolved", ", ".join(resolved), "")
    if persistent:
        table.add_row("Persistent", ", ".join(persistent), ", ".join(persistent))

    console.print(table)


def _diff_resources(id_a: str, sa: dict, id_b: str, sb: dict) -> None:
    ra = sa.get("resources", {})
    rb = sb.get("resources", {})
    if not ra or not rb:
        return

    console.print()
    table = Table(title="Resource Comparison", show_header=True)
    table.add_column("Metric", style="bold")
    table.add_column(id_a)
    table.add_column(id_b)
    table.add_column("Delta")

    for key, label in [("load_1", "Load 1m"), ("load_5", "Load 5m")]:
        va = ra.get(key, 0)
        vb = rb.get(key, 0)
        delta = vb - va
        sign = "+" if delta > 0 else ""
        table.add_row(label, f"{va:.1f}", f"{vb:.1f}", f"{sign}{delta:.1f}")

    mem_a = ra.get("mem_used_kb", 0) // 1024
    mem_b = rb.get("mem_used_kb", 0) // 1024
    delta = mem_b - mem_a
    sign = "+" if delta > 0 else ""
    table.add_row("Memory used (MB)", str(mem_a), str(mem_b), f"{sign}{delta}")

    console.print(table)


def _diff_services(id_a: str, svcs_a: list[dict], id_b: str, svcs_b: list[dict]) -> None:
    failed_a = {s["name"] for s in svcs_a if s.get("active_state") == "failed"}
    failed_b = {s["name"] for s in svcs_b if s.get("active_state") == "failed"}

    new_failures = failed_b - failed_a
    recovered = failed_a - failed_b

    if not new_failures and not recovered:
        return

    console.print()
    if new_failures:
        console.print(f"[red]New failures in {id_b}:[/red] {', '.join(new_failures)}")
    if recovered:
        console.print(f"[green]Recovered in {id_b}:[/green] {', '.join(recovered)}")


def _load_snapshot(case_dir: Path) -> dict | None:
    path = case_dir / "system_snapshot.json"
    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception:
            pass
    return None


def _load_services(case_dir: Path) -> list[dict] | None:
    path = case_dir / "services.json"
    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception:
            pass
    return None
