"""JSON report generator."""

from __future__ import annotations

import json
from datetime import datetime

from tracelens.schemas.case import CaseMetadata
from tracelens.schemas.findings import DiagnosisResult


def generate_json(
    metadata: CaseMetadata,
    result: DiagnosisResult,
    system_snapshot: dict | None = None,
) -> str:
    report = {
        "tracelens_version": "0.1.0",
        "generated_at": datetime.now().isoformat(),
        "case": metadata.model_dump(mode="json"),
        "diagnosis": {
            "overall_severity": result.overall_severity.value,
            "summary": result.summary,
            "findings": [f.model_dump(mode="json") for f in result.findings],
        },
    }

    if system_snapshot:
        report["system_snapshot"] = system_snapshot

    if result.ai_summary:
        report["ai_summary"] = result.ai_summary

    return json.dumps(report, indent=2, default=str)
