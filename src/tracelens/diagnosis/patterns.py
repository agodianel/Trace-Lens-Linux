"""Pattern detection for common Linux issues."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import timedelta

from tracelens.schemas.events import (
    JournalEvent,
    KernelEvent,
    Priority,
    ResourceSnapshot,
    ServiceUnit,
)
from tracelens.schemas.findings import Finding, Severity


def detect_restart_loops(
    journal_events: list[JournalEvent],
    services: list[ServiceUnit],
    window_minutes: int = 30,
    threshold: int = 3,
) -> list[Finding]:
    findings = []

    # Count service start events within time windows
    start_events: dict[str, list] = defaultdict(list)
    start_patterns = re.compile(
        r"(Started|Starting|Restarting|Main process exited|Service hold-off time over)",
        re.IGNORECASE,
    )

    for ev in journal_events:
        if ev.unit and start_patterns.search(ev.message):
            start_events[ev.unit].append(ev.timestamp)

    for unit, timestamps in start_events.items():
        if len(timestamps) < threshold:
            continue
        timestamps.sort()
        # Check for clusters
        for i in range(len(timestamps) - threshold + 1):
            window = timestamps[i + threshold - 1] - timestamps[i]
            if window <= timedelta(minutes=window_minutes):
                findings.append(
                    Finding(
                        title=f"Service restart loop: {unit}",
                        severity=Severity.WARNING,
                        summary=f"{unit} restarted {threshold}+ times within {window_minutes} minutes",
                        evidence=[f"Restart at {ts}" for ts in timestamps[i : i + threshold]],
                        affected_components=[unit],
                        confidence=0.8,
                        pattern="restart-loop",
                        recommended_commands=[
                            f"journalctl -u {unit} --since '{timestamps[i]}'",
                            f"systemctl status {unit}",
                        ],
                    )
                )
                break

    # Also flag currently failed services
    for svc in services:
        if svc.active_state == "failed":
            findings.append(
                Finding(
                    title=f"Failed service: {svc.name}",
                    severity=Severity.WARNING,
                    summary=f"{svc.name} is in failed state ({svc.sub_state})",
                    evidence=[f"Active: {svc.active_state}, Sub: {svc.sub_state}"],
                    affected_components=[svc.name],
                    confidence=0.95,
                    pattern="service-failed",
                    recommended_commands=[
                        f"systemctl status {svc.name}",
                        f"journalctl -u {svc.name} -n 50",
                    ],
                )
            )

    return findings


def detect_oom_events(kernel_events: list[KernelEvent]) -> list[Finding]:
    oom_patterns = [
        re.compile(r"Out of memory", re.IGNORECASE),
        re.compile(r"oom-killer", re.IGNORECASE),
        re.compile(r"Killed process (\d+)", re.IGNORECASE),
    ]

    oom_events = []
    for ev in kernel_events:
        if any(p.search(ev.message) for p in oom_patterns):
            oom_events.append(ev)

    if not oom_events:
        return []

    killed_procs = []
    for ev in oom_events:
        m = re.search(r"Killed process \d+\s*\((\S+)\)", ev.message)
        if m:
            killed_procs.append(m.group(1))

    return [
        Finding(
            title="OOM killer activity detected",
            severity=Severity.CRITICAL,
            summary=f"Kernel OOM killer was invoked {len(oom_events)} time(s)",
            evidence=[ev.message[:200] for ev in oom_events[:5]],
            affected_components=killed_procs or ["system memory"],
            confidence=0.95,
            pattern="oom-kill",
            recommended_commands=[
                "dmesg | grep -i oom",
                "free -h",
                "ps aux --sort=-%mem | head -20",
            ],
        )
    ]


def detect_disk_pressure(resources: ResourceSnapshot | None) -> list[Finding]:
    if not resources:
        return []

    findings = []
    for fs in resources.filesystems:
        if fs.use_percent >= 95:
            findings.append(
                Finding(
                    title=f"Filesystem critically full: {fs.mountpoint}",
                    severity=Severity.CRITICAL,
                    summary=f"{fs.mountpoint} ({fs.device}) is {fs.use_percent:.0f}% full",
                    evidence=[f"{fs.used_kb // 1024}MB used of {fs.total_kb // 1024}MB"],
                    affected_components=[fs.mountpoint, fs.device],
                    confidence=0.99,
                    pattern="disk-full",
                    recommended_commands=[
                        f"df -h {fs.mountpoint}",
                        f"du -sh {fs.mountpoint}/* 2>/dev/null | sort -rh | head -10",
                    ],
                )
            )
        elif fs.use_percent >= 85:
            findings.append(
                Finding(
                    title=f"Filesystem nearing full: {fs.mountpoint}",
                    severity=Severity.WARNING,
                    summary=f"{fs.mountpoint} ({fs.device}) is {fs.use_percent:.0f}% full",
                    evidence=[f"{fs.available_kb // 1024}MB remaining"],
                    affected_components=[fs.mountpoint],
                    confidence=0.9,
                    pattern="disk-pressure",
                    recommended_commands=[
                        f"df -h {fs.mountpoint}",
                        f"du -sh {fs.mountpoint}/* 2>/dev/null | sort -rh | head -10",
                    ],
                )
            )

    return findings


def detect_memory_pressure(resources: ResourceSnapshot | None) -> list[Finding]:
    if not resources or resources.mem_total_kb == 0:
        return []

    used_pct = (resources.mem_used_kb / resources.mem_total_kb) * 100
    findings = []

    if used_pct >= 95:
        findings.append(
            Finding(
                title="Critical memory pressure",
                severity=Severity.CRITICAL,
                summary=f"Memory usage at {used_pct:.0f}%",
                evidence=[
                    f"Total: {resources.mem_total_kb // 1024}MB",
                    f"Available: {resources.mem_available_kb // 1024}MB",
                ],
                affected_components=["system memory"],
                confidence=0.9,
                pattern="memory-pressure",
                recommended_commands=["free -h", "ps aux --sort=-%mem | head -15"],
            )
        )
    elif used_pct >= 85:
        findings.append(
            Finding(
                title="High memory usage",
                severity=Severity.WARNING,
                summary=f"Memory usage at {used_pct:.0f}%",
                evidence=[f"Available: {resources.mem_available_kb // 1024}MB"],
                affected_components=["system memory"],
                confidence=0.8,
                pattern="memory-pressure",
                recommended_commands=["free -h"],
            )
        )

    # Swap usage
    if resources.swap_total_kb > 0:
        swap_pct = (resources.swap_used_kb / resources.swap_total_kb) * 100
        if swap_pct >= 80:
            findings.append(
                Finding(
                    title="Heavy swap usage",
                    severity=Severity.WARNING,
                    summary=f"Swap usage at {swap_pct:.0f}%",
                    evidence=[f"Swap used: {resources.swap_used_kb // 1024}MB of {resources.swap_total_kb // 1024}MB"],
                    affected_components=["swap"],
                    confidence=0.85,
                    pattern="swap-pressure",
                    recommended_commands=["free -h", "swapon --show"],
                )
            )

    return findings


def detect_kernel_warnings(kernel_events: list[KernelEvent]) -> list[Finding]:
    findings = []

    # Cluster warnings by type
    warning_events = [e for e in kernel_events if e.level in ("err", "crit", "warning")]
    if not warning_events:
        return []

    # Group by first significant word pattern
    clusters: dict[str, list[KernelEvent]] = defaultdict(list)
    for ev in warning_events:
        # Extract a signature from the message
        words = ev.message.split()[:5]
        sig = " ".join(w for w in words if not re.match(r"^(0x[\da-f]+|\d+|[\[\]])$", w, re.I))
        if sig:
            clusters[sig[:60]].append(ev)

    for sig, events in clusters.items():
        if len(events) >= 3:
            sev = Severity.WARNING
            if any(e.level in ("crit", "err") for e in events):
                sev = Severity.WARNING
            findings.append(
                Finding(
                    title=f"Repeated kernel warning: {sig[:50]}",
                    severity=sev,
                    summary=f"{len(events)} occurrences of kernel warning pattern",
                    evidence=[e.message[:150] for e in events[:3]],
                    affected_components=["kernel"],
                    confidence=0.7,
                    pattern="kernel-warning-burst",
                    recommended_commands=["dmesg --level=err,warn"],
                )
            )

    return findings


def detect_high_load(resources: ResourceSnapshot | None) -> list[Finding]:
    if not resources:
        return []

    # Get CPU count for context
    import os

    try:
        cpu_count = os.cpu_count() or 1
    except Exception:
        cpu_count = 1

    if resources.load_1 > cpu_count * 2:
        return [
            Finding(
                title="Very high system load",
                severity=Severity.WARNING,
                summary=(
                    f"Load average {resources.load_1:.1f}/{resources.load_5:.1f}"
                    f"/{resources.load_15:.1f} (CPUs: {cpu_count})"
                ),
                evidence=[f"1min load {resources.load_1:.1f} exceeds 2x CPU count ({cpu_count})"],
                affected_components=["cpu", "scheduler"],
                confidence=0.75,
                pattern="high-load",
                recommended_commands=["top -b -n 1 | head -20", "ps aux --sort=-%cpu | head -15"],
            )
        ]

    return []


def detect_auth_failures(journal_events: list[JournalEvent]) -> list[Finding]:
    auth_patterns = [
        re.compile(r"authentication failure", re.IGNORECASE),
        re.compile(r"Failed password", re.IGNORECASE),
        re.compile(r"pam_unix.*authentication failure", re.IGNORECASE),
        re.compile(r"Invalid user", re.IGNORECASE),
    ]

    auth_fails = [ev for ev in journal_events if any(p.search(ev.message) for p in auth_patterns)]

    if len(auth_fails) < 5:
        return []

    # Count by source
    sources = Counter(ev.syslog_identifier or ev.unit for ev in auth_fails)
    top_sources = sources.most_common(3)

    return [
        Finding(
            title="Repeated authentication failures",
            severity=Severity.WARNING,
            summary=f"{len(auth_fails)} authentication failures detected",
            evidence=[f"From {src}: {cnt} failures" for src, cnt in top_sources],
            affected_components=["authentication", "pam"],
            confidence=0.8,
            pattern="auth-failures",
            recommended_commands=[
                "journalctl -t sshd | grep -i fail | tail -20",
                "lastb | head -20",
            ],
        )
    ]


def detect_error_bursts(
    journal_events: list[JournalEvent],
    window_minutes: int = 5,
    threshold: int = 50,
) -> list[Finding]:
    error_events = [
        ev for ev in journal_events if ev.priority in (Priority.ERR, Priority.CRIT, Priority.ALERT, Priority.EMERG)
    ]

    if len(error_events) < threshold:
        return []

    # Check for time-concentrated bursts
    error_events.sort(key=lambda e: e.timestamp)
    for i in range(len(error_events) - threshold + 1):
        window = error_events[i + threshold - 1].timestamp - error_events[i].timestamp
        if window <= timedelta(minutes=window_minutes):
            units = Counter(ev.unit for ev in error_events[i : i + threshold] if ev.unit)
            top_units = units.most_common(3)
            return [
                Finding(
                    title="Error burst detected",
                    severity=Severity.WARNING,
                    summary=f"{threshold}+ errors in {window_minutes} minutes",
                    evidence=[
                        f"Window: {error_events[i].timestamp} to {error_events[i + threshold - 1].timestamp}",
                        *[f"{u}: {c} errors" for u, c in top_units],
                    ],
                    affected_components=[u for u, _ in top_units],
                    confidence=0.7,
                    pattern="error-burst",
                    recommended_commands=[
                        "journalctl -p err --since '{}'".format(error_events[i].timestamp.strftime("%Y-%m-%d %H:%M:%S"))
                    ],
                )
            ]

    return []
