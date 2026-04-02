"""Tests for diagnosis patterns."""

from datetime import datetime, timedelta

from tracelens.diagnosis.patterns import (
    detect_auth_failures,
    detect_disk_pressure,
    detect_kernel_warnings,
    detect_memory_pressure,
    detect_oom_events,
    detect_restart_loops,
)
from tracelens.schemas.events import (
    FilesystemUsage,
    JournalEvent,
    KernelEvent,
    Priority,
    ResourceSnapshot,
    ServiceUnit,
)


def _make_journal(unit: str, msg: str, ts: datetime, pri: Priority = Priority.INFO) -> JournalEvent:
    return JournalEvent(timestamp=ts, priority=pri, unit=unit, message=msg)


class TestRestartLoops:
    def test_detects_restart_loop(self):
        now = datetime.now()
        events = [
            _make_journal("test.service", "Started test", now - timedelta(minutes=10)),
            _make_journal("test.service", "Started test", now - timedelta(minutes=7)),
            _make_journal("test.service", "Started test", now - timedelta(minutes=4)),
            _make_journal("test.service", "Started test", now - timedelta(minutes=1)),
        ]
        findings = detect_restart_loops(events, [])
        assert len(findings) >= 1
        assert findings[0].pattern == "restart-loop"

    def test_no_false_positive_for_normal_service(self):
        now = datetime.now()
        events = [
            _make_journal("test.service", "Started test", now - timedelta(hours=5)),
            _make_journal("test.service", "Started test", now),
        ]
        findings = detect_restart_loops(events, [])
        assert len(findings) == 0

    def test_detects_failed_service(self):
        svc = ServiceUnit(name="broken.service", active_state="failed", sub_state="failed")
        findings = detect_restart_loops([], [svc])
        assert len(findings) == 1
        assert findings[0].pattern == "service-failed"


class TestOOMDetection:
    def test_detects_oom(self):
        events = [
            KernelEvent(message="Out of memory: Killed process 1234 (myapp)"),
            KernelEvent(message="oom-killer invoked"),
        ]
        findings = detect_oom_events(events)
        assert len(findings) == 1
        assert findings[0].severity.value == "critical"

    def test_no_oom(self):
        events = [KernelEvent(message="Normal kernel message")]
        findings = detect_oom_events(events)
        assert len(findings) == 0


class TestDiskPressure:
    def test_critical_disk(self):
        res = ResourceSnapshot(
            timestamp=datetime.now(),
            filesystems=[
                FilesystemUsage(
                    device="/dev/sda1",
                    mountpoint="/",
                    total_kb=100000,
                    used_kb=96000,
                    available_kb=4000,
                    use_percent=96.0,
                ),
            ],
        )
        findings = detect_disk_pressure(res)
        assert len(findings) == 1
        assert findings[0].severity.value == "critical"

    def test_warning_disk(self):
        res = ResourceSnapshot(
            timestamp=datetime.now(),
            filesystems=[
                FilesystemUsage(
                    device="/dev/sda1",
                    mountpoint="/",
                    total_kb=100000,
                    used_kb=88000,
                    available_kb=12000,
                    use_percent=88.0,
                ),
            ],
        )
        findings = detect_disk_pressure(res)
        assert len(findings) == 1
        assert findings[0].severity.value == "warning"

    def test_healthy_disk(self):
        res = ResourceSnapshot(
            timestamp=datetime.now(),
            filesystems=[
                FilesystemUsage(
                    device="/dev/sda1",
                    mountpoint="/",
                    total_kb=100000,
                    used_kb=50000,
                    available_kb=50000,
                    use_percent=50.0,
                ),
            ],
        )
        findings = detect_disk_pressure(res)
        assert len(findings) == 0


class TestMemoryPressure:
    def test_critical_memory(self):
        res = ResourceSnapshot(
            timestamp=datetime.now(),
            mem_total_kb=16000000,
            mem_available_kb=400000,
            mem_used_kb=15600000,
        )
        findings = detect_memory_pressure(res)
        assert any(f.severity.value == "critical" for f in findings)

    def test_healthy_memory(self):
        res = ResourceSnapshot(
            timestamp=datetime.now(),
            mem_total_kb=16000000,
            mem_available_kb=8000000,
            mem_used_kb=8000000,
        )
        findings = detect_memory_pressure(res)
        assert len(findings) == 0


class TestKernelWarnings:
    def test_clusters_warnings(self):
        events = [
            KernelEvent(message="nouveau error channel timeout", level="err"),
            KernelEvent(message="nouveau error channel timeout", level="err"),
            KernelEvent(message="nouveau error channel timeout", level="err"),
        ]
        findings = detect_kernel_warnings(events)
        assert len(findings) >= 1

    def test_no_warnings(self):
        events = [KernelEvent(message="Normal boot message", level="info")]
        findings = detect_kernel_warnings(events)
        assert len(findings) == 0


class TestAuthFailures:
    def test_detects_auth_failures(self):
        now = datetime.now()
        events = [
            _make_journal("sshd.service", "Failed password for root", now - timedelta(minutes=i)) for i in range(10)
        ]
        findings = detect_auth_failures(events)
        assert len(findings) == 1
        assert findings[0].pattern == "auth-failures"

    def test_few_auth_failures_ignored(self):
        now = datetime.now()
        events = [
            _make_journal("sshd.service", "Failed password for root", now - timedelta(minutes=i)) for i in range(3)
        ]
        findings = detect_auth_failures(events)
        assert len(findings) == 0
