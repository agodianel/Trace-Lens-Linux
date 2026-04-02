"""Local storage management for captured cases."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from tracelens.config import ensure_dirs, load_settings
from tracelens.schemas.case import CaseMetadata, CaseSummary
from tracelens.schemas.findings import DiagnosisResult


def get_cases_dir() -> Path:
    settings = load_settings()
    ensure_dirs(settings)
    return settings.storage_path / "cases"


def generate_case_id(tag: str | None = None) -> str:
    now = datetime.now()
    date_part = now.strftime("%Y-%m-%d")
    cases_dir = get_cases_dir()
    existing = sorted(cases_dir.glob(f"{date_part}_*")) if cases_dir.exists() else []
    seq = len(existing) + 1
    case_id = f"{date_part}_{seq:03d}"
    if tag:
        case_id = f"{case_id}_{tag}"
    return case_id


def create_case_dir(case_id: str) -> Path:
    case_dir = get_cases_dir() / case_id
    case_dir.mkdir(parents=True, exist_ok=True)
    return case_dir


def save_metadata(case_dir: Path, metadata: CaseMetadata) -> None:
    path = case_dir / "metadata.json"
    path.write_text(metadata.model_dump_json(indent=2))


def save_journal_events(case_dir: Path, events: list) -> None:
    path = case_dir / "journal.jsonl"
    with open(path, "w") as f:
        for ev in events:
            f.write(ev.model_dump_json() + "\n")


def save_kernel_events(case_dir: Path, events: list) -> None:
    path = case_dir / "kernel.jsonl"
    with open(path, "w") as f:
        for ev in events:
            f.write(ev.model_dump_json() + "\n")


def save_services(case_dir: Path, units: list) -> None:
    path = case_dir / "services.json"
    data = [u.model_dump() for u in units]
    path.write_text(json.dumps(data, indent=2, default=str))


def save_system_snapshot(case_dir: Path, snapshot: dict) -> None:
    path = case_dir / "system_snapshot.json"
    path.write_text(json.dumps(snapshot, indent=2, default=str))


def save_findings(case_dir: Path, result: DiagnosisResult) -> None:
    path = case_dir / "findings.json"
    path.write_text(result.model_dump_json(indent=2))


def save_report(case_dir: Path, content: str, fmt: str = "md") -> Path:
    ext = {"md": "md", "html": "html", "json": "json", "text": "txt"}.get(fmt, fmt)
    path = case_dir / f"report.{ext}"
    path.write_text(content)
    return path


def list_cases() -> list[CaseSummary]:
    cases_dir = get_cases_dir()
    if not cases_dir.exists():
        return []
    summaries = []
    for case_dir in sorted(cases_dir.iterdir(), reverse=True):
        if not case_dir.is_dir():
            continue
        meta_file = case_dir / "metadata.json"
        if not meta_file.exists():
            continue
        try:
            meta = CaseMetadata.model_validate_json(meta_file.read_text())
            findings_file = case_dir / "findings.json"
            finding_count = 0
            max_sev = "ok"
            if findings_file.exists():
                diag = DiagnosisResult.model_validate_json(findings_file.read_text())
                finding_count = len(diag.findings)
                max_sev = diag.max_severity().value
            summaries.append(
                CaseSummary(
                    case_id=meta.case_id,
                    created_at=meta.created_at,
                    path=str(case_dir),
                    hostname=meta.hostname,
                    tags=meta.tags,
                    finding_count=finding_count,
                    max_severity=max_sev,
                )
            )
        except Exception:
            continue
    return summaries


def resolve_case(identifier: str) -> Path | None:
    if identifier == "latest":
        cases = list_cases()
        if cases:
            return Path(cases[0].path)
        return None
    cases_dir = get_cases_dir()
    exact = cases_dir / identifier
    if exact.is_dir() and (exact / "metadata.json").exists():
        return exact
    # partial match
    for d in sorted(cases_dir.iterdir(), reverse=True):
        if identifier in d.name and (d / "metadata.json").exists():
            return d
    return None


def load_case_metadata(case_dir: Path) -> CaseMetadata:
    return CaseMetadata.model_validate_json((case_dir / "metadata.json").read_text())


def load_case_findings(case_dir: Path) -> DiagnosisResult | None:
    path = case_dir / "findings.json"
    if path.exists():
        return DiagnosisResult.model_validate_json(path.read_text())
    return None
