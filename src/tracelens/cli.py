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


# --- AI subcommand group ---
ai_app = typer.Typer(help="Manage optional AI provider integration.", no_args_is_help=True)
app.add_typer(ai_app, name="ai")


@ai_app.command()
def activate(
    provider: str = typer.Option("anthropic", help="AI provider: anthropic"),
):
    """Activate AI-powered analysis by setting your API key."""
    import os
    from pathlib import Path

    from tracelens.config import save_ai_settings

    provider = provider.lower()
    if provider not in ("anthropic",):
        console.print(f"[red]Unknown provider '{provider}'. Supported: anthropic[/red]")
        raise typer.Exit(1)

    env_key = "ANTHROPIC_API_KEY"
    existing_key = os.environ.get(env_key, "")

    if existing_key:
        console.print(f"[green]\u2713[/green] {env_key} detected in environment")
        api_key = existing_key
    else:
        api_key = typer.prompt(f"Enter your {env_key}", hide_input=True)

    if not api_key.strip():
        console.print("[red]API key cannot be empty.[/red]")
        raise typer.Exit(1)

    config_file = save_ai_settings(enabled=True, provider=provider)
    console.print(f"[green]\u2713[/green] AI enabled in {config_file}")

    if not existing_key:
        shell = os.environ.get("SHELL", "/bin/bash")
        if "zsh" in shell:
            rc_file = os.path.expanduser("~/.zshrc")
        elif "fish" in shell:
            console.print(f"[dim]Add to your fish config: set -Ux {env_key} <key>[/dim]")
            rc_file = None
        else:
            rc_file = os.path.expanduser("~/.bashrc")

        if rc_file:
            export_line = f'export {env_key}="{api_key}"'
            rc_path = Path(rc_file)
            if rc_path.exists() and env_key in rc_path.read_text():
                console.print(f"[dim]{env_key} already in {rc_file}[/dim]")
            else:
                with open(rc_file, "a") as f:
                    f.write(f"\n# TraceLens AI\n{export_line}\n")
                console.print(f"[green]\u2713[/green] API key saved to {rc_file}")
                console.print(f"[dim]Run: source {rc_file}[/dim]")

        os.environ[env_key] = api_key

    console.print("\n[bold green]AI activated![/bold green] Run [cyan]tracelens doctor[/cyan] to verify.")


@ai_app.command()
def deactivate():
    """Disable AI-powered analysis."""
    from tracelens.config import save_ai_settings

    save_ai_settings(enabled=False, provider="none")
    console.print("[green]\u2713[/green] AI disabled.")


@ai_app.command()
def status():
    """Show current AI provider configuration."""
    import os

    from tracelens.config import load_settings

    settings = load_settings()
    ai = settings.ai

    if ai.enabled and ai.provider != "none":
        console.print(f"[green]\u2713[/green] AI enabled \u2014 provider: [cyan]{ai.provider}[/cyan]")
    else:
        console.print("[dim]\u2717 AI not activated[/dim]")
        console.print("[dim]  Run: tracelens ai activate[/dim]")
        return

    env_key = "ANTHROPIC_API_KEY" if ai.provider == "anthropic" else ""
    if env_key:
        if os.environ.get(env_key):
            console.print(f"[green]\u2713[/green] {env_key} set in environment")
        else:
            console.print(f"[yellow]\u26a0[/yellow] {env_key} not found in environment")
            console.print("[dim]  Export it or run: tracelens ai activate[/dim]")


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
