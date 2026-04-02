"""Tests for report generators."""

from datetime import datetime

from tracelens.schemas.case import CaseMetadata
from tracelens.schemas.findings import DiagnosisResult, Finding, Severity
from tracelens.reports.markdown import generate_markdown
from tracelens.reports.html import generate_html
from tracelens.reports.json_report import generate_json
from tracelens.reports.text import generate_text


def _make_case() -> tuple[CaseMetadata, DiagnosisResult]:
    meta = CaseMetadata(
        case_id="2026-04-02_001",
        hostname="testhost",
        kernel="6.12.2-arch1-1",
        distro="Arch Linux",
    )
    result = DiagnosisResult(
        findings=[
            Finding(
                title="Test finding",
                severity=Severity.WARNING,
                summary="Something is wrong",
                evidence=["evidence line 1"],
                affected_components=["test.service"],
                confidence=0.9,
                pattern="test-pattern",
                recommended_commands=["systemctl status test.service"],
            ),
        ],
        overall_severity=Severity.WARNING,
        summary="Found 1 warning(s)",
    )
    return meta, result


class TestMarkdownReport:
    def test_generates_valid_markdown(self):
        meta, result = _make_case()
        content = generate_markdown(meta, result)
        assert "# TraceLens Report" in content
        assert "2026-04-02_001" in content
        assert "Test finding" in content
        assert "systemctl status test.service" in content

    def test_handles_no_findings(self):
        meta = CaseMetadata(case_id="test", hostname="h")
        result = DiagnosisResult()
        content = generate_markdown(meta, result)
        assert "No significant issues" in content


class TestHTMLReport:
    def test_generates_valid_html(self):
        meta, result = _make_case()
        content = generate_html(meta, result)
        assert "<!DOCTYPE html>" in content
        assert "Test finding" in content
        assert "TraceLens Report" in content


class TestJSONReport:
    def test_generates_valid_json(self):
        import json
        meta, result = _make_case()
        content = generate_json(meta, result)
        data = json.loads(content)
        assert data["case"]["case_id"] == "2026-04-02_001"
        assert len(data["diagnosis"]["findings"]) == 1


class TestTextReport:
    def test_generates_text(self):
        meta, result = _make_case()
        content = generate_text(meta, result)
        assert "TRACELENS REPORT" in content
        assert "[WARN]" in content
