"""Rule-based diagnosis rules — composable detection functions."""

from __future__ import annotations

from tracelens.schemas.events import (
    JournalEvent,
    KernelEvent,
    ResourceSnapshot,
    ServiceUnit,
)
from tracelens.schemas.findings import Finding

from tracelens.diagnosis.patterns import (
    detect_auth_failures,
    detect_disk_pressure,
    detect_error_bursts,
    detect_high_load,
    detect_kernel_warnings,
    detect_memory_pressure,
    detect_oom_events,
    detect_restart_loops,
)


def run_all_rules(
    journal_events: list[JournalEvent],
    kernel_events: list[KernelEvent],
    services: list[ServiceUnit],
    resources: ResourceSnapshot | None,
) -> list[Finding]:
    findings: list[Finding] = []

    findings.extend(detect_restart_loops(journal_events, services))
    findings.extend(detect_oom_events(kernel_events))
    findings.extend(detect_disk_pressure(resources))
    findings.extend(detect_memory_pressure(resources))
    findings.extend(detect_kernel_warnings(kernel_events))
    findings.extend(detect_high_load(resources))
    findings.extend(detect_auth_failures(journal_events))
    findings.extend(detect_error_bursts(journal_events))

    # Sort by severity
    severity_order = {"critical": 0, "warning": 1, "info": 2, "ok": 3}
    findings.sort(key=lambda f: severity_order.get(f.severity.value, 9))

    return findings
