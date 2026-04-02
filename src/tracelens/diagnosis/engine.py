"""Diagnosis engine — orchestrates collection and analysis."""

from __future__ import annotations

import json
from pathlib import Path

from tracelens.schemas.events import (
    JournalEvent,
    KernelEvent,
    ResourceSnapshot,
    ServiceUnit,
)
from tracelens.schemas.findings import DiagnosisResult
from tracelens.diagnosis.rules import run_all_rules
from tracelens.diagnosis.severity import compute_overall_severity


def diagnose_live(
    since: str | None = None,
    boot: str | None = None,
    unit: str | None = None,
) -> DiagnosisResult:
    from tracelens.collectors.journal import collect_journal
    from tracelens.collectors.dmesg import collect_dmesg
    from tracelens.collectors.systemd_units import collect_units, collect_failed_units
    from tracelens.collectors.resources import collect_resources
    from tracelens.utils.time import parse_since
    from datetime import datetime

    since_dt = parse_since(since) if since else None

    journal = collect_journal(since=since_dt, boot=boot, unit=unit)
    kernel = collect_dmesg()
    services = collect_units()
    failed = collect_failed_units()

    # Merge failed into services
    failed_names = {s.name for s in failed}
    for f in failed:
        if f.name not in {s.name for s in services}:
            services.append(f)
        else:
            for s in services:
                if s.name == f.name:
                    s.active_state = "failed"

    resources = collect_resources()

    return _run_diagnosis(journal, kernel, services, resources)


def diagnose_case(case_dir: Path) -> DiagnosisResult:
    journal = _load_journal(case_dir)
    kernel = _load_kernel(case_dir)
    services = _load_services(case_dir)
    resources = _load_resources(case_dir)

    return _run_diagnosis(journal, kernel, services, resources)


def _run_diagnosis(
    journal: list[JournalEvent],
    kernel: list[KernelEvent],
    services: list[ServiceUnit],
    resources: ResourceSnapshot | None,
) -> DiagnosisResult:
    findings = run_all_rules(journal, kernel, services, resources)

    result = DiagnosisResult(findings=findings)
    result.overall_severity = compute_overall_severity(result)

    # Build summary
    if findings:
        critical = sum(1 for f in findings if f.severity.value == "critical")
        warnings = sum(1 for f in findings if f.severity.value == "warning")
        info = sum(1 for f in findings if f.severity.value == "info")
        parts = []
        if critical:
            parts.append(f"{critical} critical")
        if warnings:
            parts.append(f"{warnings} warning(s)")
        if info:
            parts.append(f"{info} info")
        result.summary = f"Found {', '.join(parts)}"
    else:
        result.summary = "No significant issues detected"

    return result


def _load_journal(case_dir: Path) -> list[JournalEvent]:
    path = case_dir / "journal.jsonl"
    if not path.exists():
        return []
    events = []
    for line in path.read_text().splitlines():
        if line.strip():
            try:
                events.append(JournalEvent.model_validate_json(line))
            except Exception:
                continue
    return events


def _load_kernel(case_dir: Path) -> list[KernelEvent]:
    path = case_dir / "kernel.jsonl"
    if not path.exists():
        return []
    events = []
    for line in path.read_text().splitlines():
        if line.strip():
            try:
                events.append(KernelEvent.model_validate_json(line))
            except Exception:
                continue
    return events


def _load_services(case_dir: Path) -> list[ServiceUnit]:
    path = case_dir / "services.json"
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text())
        return [ServiceUnit.model_validate(entry) for entry in data]
    except Exception:
        return []


def _load_resources(case_dir: Path) -> ResourceSnapshot | None:
    path = case_dir / "system_snapshot.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
        res = data.get("resources")
        if res:
            return ResourceSnapshot.model_validate(res)
    except Exception:
        pass
    return None
