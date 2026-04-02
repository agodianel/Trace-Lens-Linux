"""TraceLens dashboard — launch local Dash UI."""

from __future__ import annotations

from rich.console import Console

from tracelens.config import load_settings
from tracelens.utils.browser import open_dashboard

console = Console()


def run_dashboard(
    host: str | None = None,
    port: int | None = None,
    open_browser: bool = False,
    case_id: str | None = None,
) -> None:
    settings = load_settings()
    h = host or settings.dashboard.host
    p = port or settings.dashboard.port

    console.print(f"[blue]Starting TraceLens dashboard at http://{h}:{p}[/blue]")

    if open_browser:
        import threading

        threading.Timer(1.5, open_dashboard, args=[h, p]).start()

    try:
        from tracelens.ui.app import create_app

        app = create_app()
        app.run(host=h, port=p, debug=False)
    except ImportError as e:
        console.print(f"[red]Dashboard import error: {e}[/red]")
        console.print("[dim]Install with: uv sync --extra dev[/dim]")
    except Exception as e:
        console.print(f"[red]Dashboard error: {e}[/red]")
