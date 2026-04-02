"""Systemd unit status collector."""

from __future__ import annotations

import json

from tracelens.schemas.events import ServiceUnit
from tracelens.utils.platform import supports_launchd, supports_macos_unified_log, supports_systemd
from tracelens.utils.subprocess import run_cmd


def collect_units(include_inactive: bool = False) -> list[ServiceUnit]:
    if supports_launchd():
        return _collect_launchd_units(include_inactive)

    if not supports_systemd():
        return []

    args = [
        "systemctl",
        "list-units",
        "--type=service",
        "--output=json",
        "--no-pager",
    ]
    if include_inactive:
        args.append("--all")

    result = run_cmd(args, timeout=15)
    if result.returncode != 0:
        return _collect_units_fallback(include_inactive)

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return _collect_units_fallback(include_inactive)

    units = []
    for entry in data:
        name = entry.get("unit", "")
        if not name:
            continue
        units.append(
            ServiceUnit(
                name=name,
                load_state=entry.get("load", ""),
                active_state=entry.get("active", ""),
                sub_state=entry.get("sub", ""),
                description=entry.get("description", ""),
            )
        )

    return units


def _collect_units_fallback(include_inactive: bool) -> list[ServiceUnit]:
    args = ["systemctl", "list-units", "--type=service", "--no-pager", "--plain"]
    if include_inactive:
        args.append("--all")
    result = run_cmd(args, timeout=15)
    if result.returncode != 0:
        return []

    units = []
    for line in result.stdout.strip().splitlines():
        parts = line.split(None, 4)
        if len(parts) < 4:
            continue
        name = parts[0]
        if not name.endswith(".service"):
            continue
        units.append(
            ServiceUnit(
                name=name,
                load_state=parts[1] if len(parts) > 1 else "",
                active_state=parts[2] if len(parts) > 2 else "",
                sub_state=parts[3] if len(parts) > 3 else "",
                description=parts[4] if len(parts) > 4 else "",
            )
        )

    return units


def collect_failed_units() -> list[ServiceUnit]:
    if supports_launchd():
        return [unit for unit in _collect_launchd_units(include_inactive=True) if unit.active_state == "failed"]

    if not supports_systemd():
        return []

    result = run_cmd(["systemctl", "list-units", "--failed", "--type=service", "--no-pager", "--plain"])
    if result.returncode != 0:
        return []

    units = []
    for line in result.stdout.strip().splitlines():
        parts = line.split(None, 4)
        if len(parts) < 2:
            continue
        name = parts[0]
        if not name.endswith(".service"):
            continue
        units.append(
            ServiceUnit(
                name=name,
                load_state=parts[1] if len(parts) > 1 else "",
                active_state="failed",
                sub_state=parts[3] if len(parts) > 3 else "failed",
                description=parts[4] if len(parts) > 4 else "",
            )
        )

    return units


def get_unit_logs(unit_name: str, lines: int = 50) -> list[str]:
    if supports_launchd() and supports_macos_unified_log():
        predicate_value = unit_name.replace('"', '\\"')
        predicate = f'process CONTAINS[c] "{predicate_value}" OR eventMessage CONTAINS[c] "{predicate_value}"'
        result = run_cmd(
            [
                "log",
                "show",
                "--style",
                "syslog",
                "--last",
                "1h",
                "--predicate",
                predicate,
            ],
            timeout=30,
        )
        if result.returncode != 0:
            return []
        return result.stdout.strip().splitlines()[-lines:]

    if not supports_systemd():
        return []

    result = run_cmd(["journalctl", "-u", unit_name, "--no-pager", f"--lines={lines}", "--output=short-iso"])
    if result.returncode != 0:
        return []
    return result.stdout.strip().splitlines()


def collect_unit_details(unit_name: str) -> ServiceUnit | None:
    if supports_launchd():
        for unit in _collect_launchd_units(include_inactive=True):
            if unit.name == unit_name:
                unit.recent_logs = get_unit_logs(unit_name, lines=20)
                return unit
        return None

    if not supports_systemd():
        return None

    result = run_cmd(
        ["systemctl", "show", unit_name, "--property=LoadState,ActiveState,SubState,Description,FragmentPath"]
    )
    if result.returncode != 0:
        return None

    props = {}
    for line in result.stdout.strip().splitlines():
        if "=" in line:
            key, _, val = line.partition("=")
            props[key.strip()] = val.strip()

    logs = get_unit_logs(unit_name, lines=20)

    return ServiceUnit(
        name=unit_name,
        load_state=props.get("LoadState", ""),
        active_state=props.get("ActiveState", ""),
        sub_state=props.get("SubState", ""),
        description=props.get("Description", ""),
        fragment_path=props.get("FragmentPath", ""),
        recent_logs=logs,
    )


def _collect_launchd_units(include_inactive: bool) -> list[ServiceUnit]:
    result = run_cmd(["launchctl", "list"], timeout=20)
    if result.returncode != 0:
        return []
    return _parse_launchctl_list(result.stdout, include_inactive)


def _parse_launchctl_list(output: str, include_inactive: bool) -> list[ServiceUnit]:
    units: list[ServiceUnit] = []
    for line in output.strip().splitlines():
        if not line.strip() or line.startswith("PID"):
            continue

        parts = line.split(None, 2)
        if len(parts) != 3:
            continue

        pid, status, label = parts
        active_state = "inactive"
        sub_state = "loaded"
        if pid != "-":
            active_state = "active"
            sub_state = "running"
        elif status not in {"0", "-"}:
            active_state = "failed"
            sub_state = "failed"

        if not include_inactive and active_state == "inactive":
            continue

        units.append(
            ServiceUnit(
                name=label,
                load_state="loaded",
                active_state=active_state,
                sub_state=sub_state,
                description=label,
            )
        )

    return units
