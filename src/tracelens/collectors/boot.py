"""Boot session collector."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from tracelens.schemas.events import BootSession
from tracelens.utils.platform import (
    get_distro_name,
    is_macos,
    read_current_boot_id,
    supports_systemd,
)
from tracelens.utils.subprocess import run_cmd


def collect_boots() -> list[BootSession]:
    if not supports_systemd():
        return _collect_current_boot_only()

    result = run_cmd(["journalctl", "--list-boots", "--output=json", "--no-pager"])
    if result.returncode == 0 and result.stdout.strip():
        return _parse_boots_json(result.stdout)
    return _parse_boots_text()


def _parse_boots_json(output: str) -> list[BootSession]:
    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        return _parse_boots_text()

    sessions = []
    for entry in data:
        boot_id = entry.get("boot_id", "")
        first_ts = entry.get("first_entry")
        last_ts = entry.get("last_entry")

        boot_time = None
        if first_ts:
            try:
                boot_time = datetime.fromtimestamp(int(first_ts) / 1_000_000)
            except (ValueError, OSError):
                pass

        shutdown_time = None
        if last_ts:
            try:
                shutdown_time = datetime.fromtimestamp(int(last_ts) / 1_000_000)
            except (ValueError, OSError):
                pass

        sessions.append(
            BootSession(
                boot_id=boot_id,
                boot_time=boot_time,
                shutdown_time=shutdown_time,
            )
        )

    if sessions:
        sessions[-1].is_current = True
    return sessions


def _parse_boots_text() -> list[BootSession]:
    result = run_cmd(["journalctl", "--list-boots", "--no-pager"])
    if result.returncode != 0:
        return []

    sessions = []
    lines = result.stdout.strip().splitlines()
    for line in lines:
        parts = line.split()
        if len(parts) < 2:
            continue
        # format: offset boot_id first_timestamp—last_timestamp
        boot_id = ""
        for p in parts:
            if len(p) == 32 and all(c in "0123456789abcdef" for c in p):
                boot_id = p
                break

        sessions.append(BootSession(boot_id=boot_id))

    if sessions:
        sessions[-1].is_current = True
    return sessions


def get_current_boot_id() -> str:
    if not supports_systemd():
        return read_current_boot_id()

    result = run_cmd(["journalctl", "--output=json", "-n", "1"])
    if result.returncode == 0 and result.stdout.strip():
        for line in result.stdout.strip().splitlines():
            try:
                entry = json.loads(line)
                return entry.get("_BOOT_ID", "")
            except json.JSONDecodeError:
                continue
    return ""


def get_kernel_version() -> str:
    result = run_cmd(["uname", "-r"])
    if result.returncode == 0:
        return result.stdout.strip()
    return ""


def get_hostname() -> str:
    result = run_cmd(["hostname"])
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()
    # Fallback when hostname binary is not installed
    import socket

    return socket.gethostname()


def get_distro() -> str:
    return get_distro_name()


def _collect_current_boot_only() -> list[BootSession]:
    boot_time = _get_current_boot_time()

    return [
        BootSession(
            boot_id=read_current_boot_id(),
            boot_time=boot_time,
            is_current=True,
            kernel_version=get_kernel_version(),
        )
    ]


def _get_current_boot_time() -> datetime | None:
    if is_macos():
        result = run_cmd(["sysctl", "-n", "kern.boottime"])
        if result.returncode == 0:
            import re

            match = re.search(r"sec = (\d+)", result.stdout)
            if match:
                try:
                    return datetime.fromtimestamp(int(match.group(1)))
                except (OSError, ValueError):
                    return None
        return None

    uptime_seconds = 0.0
    uptime_path = Path("/proc/uptime")
    if uptime_path.exists():
        try:
            uptime_seconds = float(uptime_path.read_text().split()[0])
        except (OSError, ValueError, IndexError):
            uptime_seconds = 0.0

    if uptime_seconds > 0:
        from datetime import timedelta

        return datetime.now() - timedelta(seconds=uptime_seconds)
    return None
