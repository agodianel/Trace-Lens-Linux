"""TraceLens doctor — environment health check."""

from __future__ import annotations

import sys

from rich.console import Console
from rich.panel import Panel

from tracelens.config import get_storage_path, load_settings
from tracelens.utils.platform import (
    detect_init_system,
    detect_package_manager,
    get_distro_name,
    get_os_family,
)
from tracelens.utils.subprocess import cmd_available

console = Console()


def run_doctor() -> bool:
    checks: list[tuple[str, bool, str]] = []
    os_family = get_os_family()
    system_name = get_distro_name()
    init_system = detect_init_system()
    package_manager = detect_package_manager()

    # Python version
    py_ok = sys.version_info >= (3, 11)
    checks.append(
        (
            f"Python {sys.version_info.major}.{sys.version_info.minor}",
            py_ok,
            "Python 3.11+ required" if not py_ok else "",
        )
    )

    checks.append(
        (
            f"OS detected ({system_name})",
            True,
            "",
        )
    )

    checks.append(
        (
            f"Service manager detected ({init_system})",
            True,
            "",
        )
    )

    checks.append(
        (
            f"Package manager detected ({package_manager})",
            package_manager != "unknown",
            "No supported package manager detected — package history unavailable (optional)",
        )
    )

    if os_family == "macos":
        log_ok = cmd_available("log")
        checks.append(
            (
                "Unified log accessible",
                log_ok,
                "log command not found — macOS log collection unavailable",
            )
        )

        launchd_ok = cmd_available("launchctl")
        checks.append(
            (
                "launchctl accessible",
                launchd_ok,
                "launchctl not found — service analysis unavailable",
            )
        )
    else:
        j_ok = cmd_available("journalctl")
        checks.append(
            (
                "journalctl accessible",
                j_ok,
                "journalctl not found — falling back to /var/log/syslog or /var/log/messages when available",
            )
        )

        s_ok = cmd_available("systemctl")
        checks.append(
            (
                "systemctl accessible",
                s_ok,
                "systemctl not found — service and boot-history analysis will be limited",
            )
        )

    # dmesg
    d_ok = cmd_available("dmesg")
    checks.append(("dmesg accessible", d_ok, "dmesg not found — kernel log collection limited"))

    # Data directory writable
    storage = get_storage_path()
    try:
        storage.mkdir(parents=True, exist_ok=True)
        test_file = storage / ".doctor_test"
        test_file.write_text("ok")
        test_file.unlink()
        dir_ok = True
    except OSError:
        dir_ok = False
    checks.append((f"Data directory writable ({storage})", dir_ok, "Cannot write to data directory"))

    # Dashboard dependencies
    dash_ok = True
    try:
        import dash  # noqa: F401
        import plotly  # noqa: F401
    except ImportError:
        dash_ok = False
    checks.append(
        (
            "Dashboard dependencies (dash, plotly)",
            dash_ok,
            "Install with: uv sync --extra dev",
        )
    )

    # Service mode
    settings = load_settings()
    service_status = _check_service()
    checks.append(("Service mode", service_status is not None, service_status or "not installed (optional)"))

    # AI provider
    ai_configured = settings.ai.enabled and settings.ai.provider != "none"
    ai_msg = f"Provider: {settings.ai.provider}" if ai_configured else "not configured (optional)"
    checks.append(("AI provider", ai_configured, ai_msg))

    # Render
    lines = []
    all_ok = True
    for label, ok, note in checks:
        if ok:
            lines.append(f"[green]✓[/green] {label}")
        elif note and any(kw in note.lower() for kw in ("optional", "not installed", "not configured")):
            lines.append(f"[dim]✗ {label}: {note}[/dim]")
        else:
            lines.append(f"[red]✗[/red] {label}")
            if note:
                lines.append(f"  [dim]{note}[/dim]")
            all_ok = False

    lines.append("")
    if all_ok:
        lines.append("[green bold]Status: Ready[/green bold]")
    else:
        lines.append("[yellow bold]Status: Issues detected[/yellow bold]")

    console.print(Panel("\n".join(lines), title="TraceLens Doctor", border_style="blue"))
    return all_ok


def _check_service() -> str | None:
    from tracelens.utils.subprocess import run_cmd

    if not cmd_available("systemctl"):
        return "unsupported on non-systemd systems (optional)"
    result = run_cmd(["systemctl", "is-active", "tracelens.service"])
    if result.returncode == 0:
        return f"active ({result.stdout.strip()})"
    # Try user service
    result = run_cmd(["systemctl", "--user", "is-active", "tracelens.service"])
    if result.returncode == 0:
        return f"active (user: {result.stdout.strip()})"
    return None
