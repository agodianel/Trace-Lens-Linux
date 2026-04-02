"""TraceLens CLI — main entry point."""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console

app = typer.Typer(
    name="tracelens",
    help="TraceLens Linux — local-first diagnostics platform.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


@app.command()
def doctor():
    """Check environment health and permissions."""
    from tracelens.doctor import run_doctor

    run_doctor()


@app.command()
def capture(
    since: Optional[str] = typer.Option(None, help="Time window start, e.g. '1 hour ago'"),
    boot: Optional[str] = typer.Option(None, help="Boot to capture: current, previous, or boot ID"),
    unit: Optional[str] = typer.Option(None, help="Filter to a specific systemd unit"),
    tag: Optional[str] = typer.Option(None, help="Tag for this capture case"),
):
    """Capture structured system evidence into a local case."""
    from tracelens.capture import run_capture

    run_capture(since=since, boot=boot, unit=unit, tag=tag)


@app.command()
def diagnose(
    case_id: Optional[str] = typer.Argument(None, help="Case ID or 'latest'. Omit for live diagnosis."),
    since: Optional[str] = typer.Option(None, help="Time window for live diagnosis"),
    boot: Optional[str] = typer.Option(None, help="Boot to diagnose: current, previous"),
    unit: Optional[str] = typer.Option(None, help="Filter to a specific systemd unit"),
):
    """Analyze the current system or a captured case."""
    from tracelens.diagnose import run_diagnose

    run_diagnose(case_id=case_id, since=since, boot=boot, unit=unit)


@app.command()
def report(
    case_id: str = typer.Argument("latest", help="Case ID or 'latest'"),
    fmt: str = typer.Option("md", "--format", "-f", help="Output format: md, html, json, text"),
):
    """Generate a readable report from a captured case."""
    from tracelens.report import run_report

    run_report(case_id=case_id, fmt=fmt)


@app.command()
def ui(
    host: Optional[str] = typer.Option(None, help="Dashboard host"),
    port: Optional[int] = typer.Option(None, help="Dashboard port"),
    open: bool = typer.Option(False, "--open", help="Open browser automatically"),
    case_id: Optional[str] = typer.Argument(None, help="Case to display"),
):
    """Launch the local web dashboard."""
    from tracelens.dashboard import run_dashboard

    run_dashboard(host=host, port=port, open_browser=open, case_id=case_id)


@app.command()
def diff(
    case_a: str = typer.Argument(..., help="First case ID"),
    case_b: str = typer.Argument(..., help="Second case ID"),
):
    """Compare two captured cases."""
    from tracelens.diff import run_diff

    run_diff(case_a=case_a, case_b=case_b)


@app.command()
def service(
    action: str = typer.Argument(..., help="Action: install, enable, disable, status, logs"),
):
    """Manage the optional background monitoring service."""
    from tracelens.service import run_service_command

    run_service_command(action=action)


@app.command(name="list")
def list_cases():
    """List all captured cases."""
    from rich.table import Table

    from tracelens.storage import list_cases as _list_cases

    cases = _list_cases()
    if not cases:
        console.print("[dim]No cases captured yet. Run 'tracelens capture' to create one.[/dim]")
        return

    table = Table(title="Captured Cases", show_header=True)
    table.add_column("Case ID", style="cyan")
    table.add_column("Created")
    table.add_column("Host")
    table.add_column("Findings", justify="right")
    table.add_column("Severity")
    table.add_column("Tags")

    sev_styles = {"critical": "red", "warning": "yellow", "info": "blue", "ok": "green"}
    for c in cases:
        style = sev_styles.get(c.max_severity, "dim")
        table.add_row(
            c.case_id,
            c.created_at.strftime("%Y-%m-%d %H:%M"),
            c.hostname,
            str(c.finding_count),
            f"[{style}]{c.max_severity}[/{style}]",
            ", ".join(c.tags) if c.tags else "",
        )

    console.print(table)


def main():
    app()


if __name__ == "__main__":
    main()
