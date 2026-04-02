"""Kernel message collector using dmesg."""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from tracelens.schemas.events import KernelEvent
from tracelens.utils.platform import is_macos
from tracelens.utils.subprocess import run_cmd

_DMESG_LINE = re.compile(r"^\[\s*([\d.]+)\]\s*(.*)")
_LEVEL_TAGS = {
    "emerg": "emerg",
    "alert": "alert",
    "crit": "crit",
    "err": "err",
    "warn": "warning",
    "notice": "notice",
    "info": "info",
    "debug": "debug",
}

_OOM_PATTERNS = [
    re.compile(r"Out of memory", re.IGNORECASE),
    re.compile(r"oom-killer", re.IGNORECASE),
    re.compile(r"Killed process", re.IGNORECASE),
    re.compile(r"invoked oom-killer", re.IGNORECASE),
]

_HARDWARE_PATTERNS = [
    re.compile(r"hardware error", re.IGNORECASE),
    re.compile(r"mce:", re.IGNORECASE),
    re.compile(r"ACPI\s+Error", re.IGNORECASE),
    re.compile(r"I/O error", re.IGNORECASE),
    re.compile(r"device\s+reported\s+error", re.IGNORECASE),
]


def collect_dmesg(level: str | None = None) -> list[KernelEvent]:
    if is_macos():
        result = run_cmd(["dmesg"], timeout=15)
        if result.returncode != 0:
            return []
        return _parse_dmesg(result.stdout)

    args = ["dmesg", "--time-format=reltime", "--nopager"]
    if level:
        args.extend(["--level", level])

    result = run_cmd(args, timeout=15)
    if result.returncode != 0:
        # Try without reltime (older kernels)
        args = ["dmesg"]
        if level:
            args.extend(["--level", level])
        result = run_cmd(args, timeout=15)
        if result.returncode != 0:
            return []

    return _parse_dmesg(result.stdout)


def _parse_dmesg(output: str) -> list[KernelEvent]:
    events = []
    boot_time = _get_boot_time()

    for line in output.strip().splitlines():
        line = line.strip()
        if not line:
            continue

        m = _DMESG_LINE.match(line)
        ts = None
        msg = line
        if m:
            try:
                offset = float(m.group(1))
                if boot_time:
                    ts = boot_time + timedelta(seconds=offset)
            except ValueError:
                pass
            msg = m.group(2)

        level = _guess_level(msg)
        events.append(
            KernelEvent(
                timestamp=ts,
                level=level,
                message=msg,
                raw=line,
            )
        )

    return events


def _guess_level(msg: str) -> str:
    lower = msg.lower()
    if "panic" in lower:
        return "crit"
    if any(p.search(msg) for p in _OOM_PATTERNS):
        return "crit"
    if any(p.search(msg) for p in _HARDWARE_PATTERNS):
        return "err"
    if "error" in lower or "fail" in lower:
        return "err"
    if "warn" in lower:
        return "warning"
    return "info"


def _get_boot_time() -> datetime | None:
    if is_macos():
        result = run_cmd(["sysctl", "-n", "kern.boottime"])
        if result.returncode == 0:
            match = re.search(r"sec = (\d+)", result.stdout)
            if match:
                try:
                    return datetime.fromtimestamp(int(match.group(1)))
                except (OSError, ValueError):
                    return None

    result = run_cmd(["uptime", "-s"])
    if result.returncode == 0 and result.stdout.strip():
        try:
            return datetime.strptime(result.stdout.strip(), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass
    return None


def detect_oom_events(events: list[KernelEvent]) -> list[KernelEvent]:
    return [e for e in events if any(p.search(e.message) for p in _OOM_PATTERNS)]


def detect_hardware_errors(events: list[KernelEvent]) -> list[KernelEvent]:
    return [e for e in events if any(p.search(e.message) for p in _HARDWARE_PATTERNS)]
