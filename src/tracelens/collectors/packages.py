"""Package history collector — distro-aware."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from tracelens.schemas.events import PackageChange
from tracelens.utils.platform import detect_package_manager
from tracelens.utils.subprocess import run_cmd


def collect_package_history(limit: int = 200) -> list[PackageChange]:
    package_manager = detect_package_manager()
    if package_manager == "brew":
        return _collect_homebrew(limit)
    if package_manager == "port":
        return _collect_macports(limit)
    if package_manager == "pacman":
        return _collect_pacman(limit)
    if package_manager == "apt":
        return _collect_apt(limit)
    if package_manager in {"dnf", "yum"}:
        return _collect_dnf(limit)
    if package_manager == "zypper":
        return _collect_zypper(limit)
    return []


def _collect_pacman(limit: int) -> list[PackageChange]:
    log_path = Path("/var/log/pacman.log")
    if not log_path.exists():
        return []

    try:
        lines = log_path.read_text().splitlines()
    except PermissionError:
        return []

    # [2026-04-01T14:32:05+0000] [ALPM] upgraded linux (6.12.1-1 -> 6.12.2-1)
    pattern = re.compile(
        r"\[(\d{4}-\d{2}-\d{2}T[\d:]+)[^\]]*\]\s+\[ALPM\]\s+"
        r"(installed|upgraded|removed)\s+(\S+)\s*(.*)"
    )

    changes = []
    for line in reversed(lines):
        m = pattern.match(line)
        if not m:
            continue
        try:
            ts = datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            continue

        action = m.group(2)
        package = m.group(3)
        version_info = m.group(4).strip("() ")
        old_ver = ""
        new_ver = ""
        if " -> " in version_info:
            old_ver, _, new_ver = version_info.partition(" -> ")
        elif action == "installed":
            new_ver = version_info
        elif action == "removed":
            old_ver = version_info

        changes.append(
            PackageChange(
                timestamp=ts,
                action=action,
                package=package,
                old_version=old_ver,
                new_version=new_ver,
            )
        )
        if len(changes) >= limit:
            break

    return changes


def _collect_apt(limit: int) -> list[PackageChange]:
    log_path = Path("/var/log/apt/history.log")
    if not log_path.exists():
        return []

    result = run_cmd(["tail", f"-n{limit * 5}", str(log_path)])
    if result.returncode != 0:
        return []

    changes = []
    current_ts = None
    for line in result.stdout.splitlines():
        if line.startswith("Start-Date:"):
            date_str = line.split(":", 1)[1].strip()
            try:
                current_ts = datetime.strptime(date_str, "%Y-%m-%d  %H:%M:%S")
            except ValueError:
                current_ts = None
        elif line.startswith(("Install:", "Upgrade:", "Remove:")) and current_ts:
            action = line.split(":")[0].lower()
            if action == "install":
                action = "installed"
            elif action == "upgrade":
                action = "upgraded"
            elif action == "remove":
                action = "removed"
            pkgs = line.split(":", 1)[1].strip()
            for pkg_entry in pkgs.split("),"):
                pkg_entry = pkg_entry.strip().rstrip(")")
                pkg_name = pkg_entry.split("(")[0].strip().split(":")[0]
                if pkg_name:
                    changes.append(
                        PackageChange(
                            timestamp=current_ts,
                            action=action,
                            package=pkg_name,
                        )
                    )
                    if len(changes) >= limit:
                        return changes

    return changes


def _collect_dnf(limit: int) -> list[PackageChange]:
    result = run_cmd(["dnf", "history", "list", "--json"], timeout=15)
    if result.returncode != 0:
        result = run_cmd(["yum", "history", "list"], timeout=15)
        if result.returncode != 0:
            return []
    # Basic fallback — just note that package changes occurred
    return []


def _collect_zypper(limit: int) -> list[PackageChange]:
    log_path = Path("/var/log/zypp/history")
    if not log_path.exists():
        return []

    try:
        lines = log_path.read_text(errors="replace").splitlines()
    except OSError:
        return []

    changes: list[PackageChange] = []
    for line in reversed(lines):
        if line.startswith("#") or "|install|" not in line and "|remove|" not in line and "|command|" not in line:
            continue
        parts = line.split("|")
        if len(parts) < 4:
            continue
        try:
            ts = datetime.strptime(parts[0].strip(), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue

        action = parts[1].strip()
        package = parts[2].strip()
        version = parts[3].strip()
        normalized_action = {
            "install": "installed",
            "remove": "removed",
        }.get(action, action)
        changes.append(
            PackageChange(
                timestamp=ts,
                action=normalized_action,
                package=package,
                new_version=version if normalized_action == "installed" else "",
                old_version=version if normalized_action == "removed" else "",
            )
        )
        if len(changes) >= limit:
            break

    return changes


def _collect_homebrew(limit: int) -> list[PackageChange]:
    result = run_cmd(["brew", "list", "--versions"], timeout=20)
    if result.returncode != 0:
        return []

    timestamp = datetime.now()
    changes: list[PackageChange] = []
    for line in result.stdout.strip().splitlines()[:limit]:
        parts = line.split()
        if len(parts) < 2:
            continue
        changes.append(
            PackageChange(
                timestamp=timestamp,
                action="installed",
                package=parts[0],
                new_version=" ".join(parts[1:]),
            )
        )
    return changes


def _collect_macports(limit: int) -> list[PackageChange]:
    result = run_cmd(["port", "installed"], timeout=20)
    if result.returncode != 0:
        return []

    timestamp = datetime.now()
    changes: list[PackageChange] = []
    for line in result.stdout.strip().splitlines():
        if not line or line.startswith("The following ports are currently installed"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        package = parts[0]
        version = parts[1].lstrip("@")
        changes.append(
            PackageChange(
                timestamp=timestamp,
                action="installed",
                package=package,
                new_version=version,
            )
        )
        if len(changes) >= limit:
            break
    return changes
