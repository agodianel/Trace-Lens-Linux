"""TraceLens report — generate readable reports from cases."""

from __future__ import annotations

import json

from rich.console import Console

from tracelens.reports.html import generate_html
from tracelens.reports.json_report import generate_json
from tracelens.reports.markdown import generate_markdown
from tracelens.reports.text import generate_text
from tracelens.schemas.findings import DiagnosisResult
from tracelens.storage import (
    load_case_findings,
    load_case_metadata,
    resolve_case,
    save_report,
)

console = Console()


def run_report(case_id: str, fmt: str = "md") -> str | None:
    case_dir = resolve_case(case_id)
    if not case_dir:
        console.print(f"[red]Case not found: {case_id}[/red]")
        return None

    metadata = load_case_metadata(case_dir)
    result = load_case_findings(case_dir)
    if not result:
        console.print("[yellow]No findings for this case. Run 'tracelens diagnose' first.[/yellow]")
        result = DiagnosisResult()

    # Load system snapshot
    snapshot_path = case_dir / "system_snapshot.json"
    snapshot = None
    if snapshot_path.exists():
        try:
            snapshot = json.loads(snapshot_path.read_text())
        except Exception:
            pass

    generators = {
        "md": generate_markdown,
        "html": generate_html,
        "json": generate_json,
        "text": generate_text,
    }

    gen = generators.get(fmt)
    if not gen:
        console.print(f"[red]Unknown format: {fmt}. Use: md, html, json, text[/red]")
        return None

    content = gen(metadata, result, snapshot)
    report_path = save_report(case_dir, content, fmt)

    console.print(f"[green]Report generated:[/green] {report_path}")
    return str(report_path)
