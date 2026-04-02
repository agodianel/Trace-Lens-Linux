"""Tests for schemas."""

from datetime import datetime

from tracelens.schemas.case import CaseMetadata
from tracelens.schemas.events import JournalEvent, Priority
from tracelens.schemas.findings import DiagnosisResult, Finding, Severity


class TestJournalEvent:
    def test_severity_rank(self):
        e = JournalEvent(timestamp=datetime.now(), priority=Priority.ERR)
        assert e.severity_rank() == 3

    def test_default_priority(self):
        e = JournalEvent(timestamp=datetime.now())
        assert e.priority == Priority.INFO


class TestDiagnosisResult:
    def test_max_severity(self):
        r = DiagnosisResult(
            findings=[
                Finding(title="a", severity=Severity.INFO),
                Finding(title="b", severity=Severity.CRITICAL),
            ]
        )
        assert r.max_severity() == Severity.CRITICAL

    def test_empty_findings(self):
        r = DiagnosisResult()
        assert r.max_severity() == Severity.OK


class TestCaseMetadata:
    def test_default_tags(self):
        m = CaseMetadata(case_id="test")
        assert m.tags == []
