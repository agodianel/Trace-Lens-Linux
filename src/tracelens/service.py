"""TraceLens service — manage systemd integration."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from rich.console import Console

from tracelens.config import get_storage_path
from tracelens.utils.platform import supports_systemd
from tracelens.utils.subprocess import run_cmd

console = Console()

_SYSTEM_UNIT = """[Unit]
Description=TraceLens Linux Diagnostics Service
After=network.target

[Service]
Type=simple
ExecStart={python} -m tracelens.service --run
Restart=on-failure
RestartSec=30
StandardOutput=journal
StandardError=journal
SyslogIdentifier=tracelens

[Install]
WantedBy=multi-user.target
"""

_USER_UNIT = """[Unit]
Description=TraceLens Linux Diagnostics Service (User)
After=default.target

[Service]
Type=simple
ExecStart={python} -m tracelens.service --run
Restart=on-failure
RestartSec=30
StandardOutput=journal
StandardError=journal
SyslogIdentifier=tracelens

[Install]
WantedBy=default.target
"""


def run_service_command(action: str) -> None:
    actions = {
        "install": _install,
        "enable": _enable,
        "disable": _disable,
        "status": _status,
        "logs": _logs,
    }

    handler = actions.get(action)
    if not handler:
        console.print(f"[red]Unknown service action: {action}[/red]")
        console.print(f"[dim]Available: {', '.join(actions.keys())}[/dim]")
        return

    handler()


def _install() -> None:
    if not supports_systemd():
        console.print("[yellow]Service mode requires systemd and is unavailable on this system.[/yellow]")
        return

    python = sys.executable
    is_root = os.geteuid() == 0

    if is_root:
        unit_path = Path("/etc/systemd/system/tracelens.service")
        content = _SYSTEM_UNIT.format(python=python)
        kind = "system"
    else:
        unit_dir = Path.home() / ".config" / "systemd" / "user"
        unit_dir.mkdir(parents=True, exist_ok=True)
        unit_path = unit_dir / "tracelens.service"
        content = _USER_UNIT.format(python=python)
        kind = "user"

    unit_path.write_text(content)
    console.print(f"[green]Installed {kind} service:[/green] {unit_path}")

    if is_root:
        run_cmd(["systemctl", "daemon-reload"])
        console.print("[dim]Run: sudo systemctl enable --now tracelens.service[/dim]")
    else:
        run_cmd(["systemctl", "--user", "daemon-reload"])
        console.print("[dim]Run: systemctl --user enable --now tracelens.service[/dim]")


def _enable() -> None:
    if not supports_systemd():
        console.print("[yellow]Service mode requires systemd and is unavailable on this system.[/yellow]")
        return

    is_root = os.geteuid() == 0
    if is_root:
        result = run_cmd(["systemctl", "enable", "--now", "tracelens.service"])
    else:
        result = run_cmd(["systemctl", "--user", "enable", "--now", "tracelens.service"])

    if result.returncode == 0:
        console.print("[green]Service enabled and started.[/green]")
    else:
        console.print(f"[red]Failed to enable service:[/red] {result.stderr.strip()}")
        console.print("[dim]Run 'tracelens service install' first if not installed.[/dim]")


def _disable() -> None:
    if not supports_systemd():
        console.print("[yellow]Service mode requires systemd and is unavailable on this system.[/yellow]")
        return

    is_root = os.geteuid() == 0
    if is_root:
        result = run_cmd(["systemctl", "disable", "--now", "tracelens.service"])
    else:
        result = run_cmd(["systemctl", "--user", "disable", "--now", "tracelens.service"])

    if result.returncode == 0:
        console.print("[green]Service disabled and stopped.[/green]")
    else:
        console.print(f"[yellow]{result.stderr.strip()}[/yellow]")


def _status() -> None:
    if not supports_systemd():
        console.print("[yellow]Service mode requires systemd and is unavailable on this system.[/yellow]")
        return

    is_root = os.geteuid() == 0
    if is_root:
        result = run_cmd(["systemctl", "status", "tracelens.service"])
    else:
        result = run_cmd(["systemctl", "--user", "status", "tracelens.service"])

    if result.stdout:
        console.print(result.stdout)
    else:
        console.print("[yellow]Service not found or not running.[/yellow]")


def _logs() -> None:
    if not supports_systemd():
        console.print("[yellow]Service mode requires systemd and is unavailable on this system.[/yellow]")
        return

    is_root = os.geteuid() == 0
    if is_root:
        result = run_cmd(["journalctl", "-u", "tracelens.service", "--no-pager", "-n", "50"])
    else:
        result = run_cmd(["journalctl", "--user-unit", "tracelens.service", "--no-pager", "-n", "50"])

    if result.stdout:
        console.print(result.stdout)
    else:
        console.print("[dim]No service logs found.[/dim]")


def service_loop() -> None:
    """Main service loop for background monitoring."""
    import time
    from tracelens.config import load_settings
    from tracelens.capture import run_capture

    settings = load_settings()
    interval = settings.service.polling_interval

    console.print(f"[blue]TraceLens service starting (interval: {interval}s)[/blue]")

    while True:
        try:
            run_capture(since=f"{interval} seconds ago", tag="auto")
        except Exception as e:
            console.print(f"[red]Capture error: {e}[/red]")
        time.sleep(interval)


if __name__ == "__main__":
    import sys
    if "--run" in sys.argv:
        service_loop()
