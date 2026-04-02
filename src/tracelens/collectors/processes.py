"""Process snapshot collector."""

from __future__ import annotations

from tracelens.schemas.events import ProcessInfo
from tracelens.utils.subprocess import run_cmd


def collect_top_processes(sort_by: str = "cpu", count: int = 15) -> list[ProcessInfo]:
    sort_key = "%cpu" if sort_by == "cpu" else "%mem"
    result = run_cmd(["ps", "aux", "--sort", f"-{sort_key}", "--no-headers"], timeout=10)
    if result.returncode != 0:
        return []

    procs = []
    for line in result.stdout.strip().splitlines()[:count]:
        parts = line.split(None, 10)
        if len(parts) < 11:
            continue
        try:
            procs.append(
                ProcessInfo(
                    pid=int(parts[1]),
                    user=parts[0],
                    cpu_percent=float(parts[2]),
                    mem_percent=float(parts[3]),
                    vsz_kb=int(parts[4]),
                    rss_kb=int(parts[5]),
                    command=parts[10],
                )
            )
        except (ValueError, IndexError):
            continue

    return procs


def collect_cpu_hogs(threshold: float = 50.0) -> list[ProcessInfo]:
    procs = collect_top_processes(sort_by="cpu", count=50)
    return [p for p in procs if p.cpu_percent >= threshold]


def collect_mem_hogs(threshold: float = 20.0) -> list[ProcessInfo]:
    procs = collect_top_processes(sort_by="mem", count=50)
    return [p for p in procs if p.mem_percent >= threshold]
