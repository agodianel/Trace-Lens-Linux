"""System resource snapshot collector."""

from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path

from tracelens.schemas.events import FilesystemUsage, ResourceSnapshot
from tracelens.utils.platform import is_macos
from tracelens.utils.subprocess import run_cmd


def collect_resources() -> ResourceSnapshot:
    load = _get_load_avg()
    mem = _get_memory()
    swap = _get_swap()
    filesystems = _get_filesystems()

    return ResourceSnapshot(
        timestamp=datetime.now(),
        load_1=load[0],
        load_5=load[1],
        load_15=load[2],
        mem_total_kb=mem.get("total", 0),
        mem_available_kb=mem.get("available", 0),
        mem_used_kb=mem.get("used", 0),
        swap_total_kb=swap.get("total", 0),
        swap_used_kb=swap.get("used", 0),
        filesystems=filesystems,
    )


def _get_load_avg() -> tuple[float, float, float]:
    try:
        return os.getloadavg()
    except (AttributeError, OSError):
        pass

    try:
        content = Path("/proc/loadavg").read_text()
        parts = content.split()
        return float(parts[0]), float(parts[1]), float(parts[2])
    except (OSError, ValueError, IndexError):
        if is_macos():
            result = run_cmd(["sysctl", "-n", "vm.loadavg"])
            if result.returncode == 0:
                matches = re.findall(r"[-+]?\d+\.\d+", result.stdout)
                if len(matches) >= 3:
                    return float(matches[0]), float(matches[1]), float(matches[2])
        return 0.0, 0.0, 0.0


def _get_memory() -> dict[str, int]:
    if is_macos():
        total_result = run_cmd(["sysctl", "-n", "hw.memsize"])
        vm_result = run_cmd(["vm_stat"])
        if total_result.returncode != 0 or vm_result.returncode != 0:
            return {}
        try:
            total_bytes = int(total_result.stdout.strip())
        except ValueError:
            return {}
        return _parse_macos_vm_stat(vm_result.stdout, total_bytes)

    info: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if ":" not in line:
                continue
            key, _, val = line.partition(":")
            val = val.strip().replace(" kB", "")
            key = key.strip()
            try:
                kb = int(val)
            except ValueError:
                continue
            if key == "MemTotal":
                info["total"] = kb
            elif key == "MemAvailable":
                info["available"] = kb
            elif key == "MemFree":
                info.setdefault("available", kb)
    except OSError:
        pass
    info["used"] = info.get("total", 0) - info.get("available", 0)
    return info


def _get_swap() -> dict[str, int]:
    if is_macos():
        result = run_cmd(["sysctl", "vm.swapusage"])
        if result.returncode != 0:
            return {}
        return _parse_macos_swapusage(result.stdout)

    info: dict[str, int] = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            key, _, val = line.partition(":")
            val = val.strip().replace(" kB", "")
            try:
                kb = int(val)
            except ValueError:
                continue
            if key.strip() == "SwapTotal":
                info["total"] = kb
            elif key.strip() == "SwapFree":
                info["free"] = kb
    except OSError:
        pass
    info["used"] = info.get("total", 0) - info.get("free", 0)
    return info


def _get_filesystems() -> list[FilesystemUsage]:
    if is_macos():
        result = run_cmd(["df", "-kP"])
        if result.returncode != 0:
            return []

        filesystems = []
        for line in result.stdout.strip().splitlines()[1:]:
            parts = line.split()
            if len(parts) < 6:
                continue
            try:
                filesystems.append(
                    FilesystemUsage(
                        device=parts[0],
                        total_kb=int(parts[1]),
                        used_kb=int(parts[2]),
                        available_kb=int(parts[3]),
                        use_percent=float(parts[4].rstrip("%")),
                        mountpoint=" ".join(parts[5:]),
                    )
                )
            except (ValueError, IndexError):
                continue

        return filesystems

    result = run_cmd(
        [
            "df",
            "--output=source,target,size,used,avail,pcent",
            "-k",
            "--exclude-type=tmpfs",
            "--exclude-type=devtmpfs",
            "--exclude-type=squashfs",
            "--exclude-type=overlay",
        ]
    )
    if result.returncode != 0:
        return []

    filesystems = []
    for line in result.stdout.strip().splitlines()[1:]:  # skip header
        parts = line.split()
        if len(parts) < 6:
            continue
        try:
            pct = parts[5].rstrip("%")
            filesystems.append(
                FilesystemUsage(
                    device=parts[0],
                    mountpoint=parts[1],
                    total_kb=int(parts[2]),
                    used_kb=int(parts[3]),
                    available_kb=int(parts[4]),
                    use_percent=float(pct),
                )
            )
        except (ValueError, IndexError):
            continue

    return filesystems


def _parse_macos_vm_stat(output: str, total_bytes: int) -> dict[str, int]:
    page_size_match = re.search(r"page size of (\d+) bytes", output)
    if not page_size_match:
        return {}

    page_size = int(page_size_match.group(1))
    page_counts: dict[str, int] = {}
    for line in output.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        cleaned = value.replace(".", "").replace(",", "")
        match = re.search(r"(\d+)", cleaned)
        if not match:
            continue
        page_counts[key.strip().lower()] = int(match.group(1))

    available_pages = sum(
        page_counts.get(name, 0)
        for name in (
            "pages free",
            "pages inactive",
            "pages speculative",
            "pages purgeable",
        )
    )
    total_kb = total_bytes // 1024
    available_kb = min(total_kb, (available_pages * page_size) // 1024)
    used_kb = max(total_kb - available_kb, 0)
    return {
        "total": total_kb,
        "available": available_kb,
        "used": used_kb,
    }


def _parse_macos_swapusage(output: str) -> dict[str, int]:
    values: dict[str, int] = {}
    for key, amount, unit in re.findall(r"(total|used|free)\s*=\s*([0-9.]+)([KMGTP])", output, re.IGNORECASE):
        values[key.lower()] = _size_to_kb(float(amount), unit)
    return {
        "total": values.get("total", 0),
        "free": values.get("free", 0),
        "used": values.get("used", 0),
    }


def _size_to_kb(amount: float, unit: str) -> int:
    multipliers = {
        "K": 1,
        "M": 1024,
        "G": 1024 * 1024,
        "T": 1024 * 1024 * 1024,
        "P": 1024 * 1024 * 1024 * 1024,
    }
    return int(amount * multipliers[unit.upper()])
