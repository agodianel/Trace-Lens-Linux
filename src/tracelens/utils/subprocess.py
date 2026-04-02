"""Subprocess helpers for safe command execution."""

from __future__ import annotations

import subprocess


def run_cmd(
    args: list[str],
    timeout: int = 30,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=check,
        )
    except FileNotFoundError:
        return subprocess.CompletedProcess(args, returncode=127, stdout="", stderr=f"Command not found: {args[0]}")
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, returncode=124, stdout="", stderr="Command timed out")


def cmd_available(name: str) -> bool:
    result = run_cmd(["which", name])
    return result.returncode == 0
