"""Tests for platform-aware helpers and parsers."""

from subprocess import CompletedProcess

from tracelens.collectors.resources import _parse_macos_swapusage, _parse_macos_vm_stat
from tracelens.collectors.systemd_units import _parse_launchctl_list
from tracelens.utils import platform as platform_utils


def test_detect_package_manager_prefers_brew(monkeypatch):
    monkeypatch.setattr(platform_utils, "cmd_available", lambda name: name == "brew")
    assert platform_utils.detect_package_manager() == "brew"


def test_get_distro_name_macos(monkeypatch):
    monkeypatch.setattr(platform_utils.py_platform, "system", lambda: "Darwin")

    def fake_run_cmd(args, timeout=30, check=False):
        if args == ["sw_vers", "-productName"]:
            return CompletedProcess(args, 0, "macOS\n", "")
        if args == ["sw_vers", "-productVersion"]:
            return CompletedProcess(args, 0, "15.4\n", "")
        return CompletedProcess(args, 1, "", "")

    monkeypatch.setattr(platform_utils, "run_cmd", fake_run_cmd)
    assert platform_utils.get_distro_name() == "macOS 15.4"


def test_parse_launchctl_list_marks_failed_and_active():
    output = """PID     Status  Label
123     0       com.apple.WindowServer
-       78      com.example.failed
-       0       com.example.idle
"""

    units = _parse_launchctl_list(output, include_inactive=True)
    assert [unit.active_state for unit in units] == ["active", "failed", "inactive"]
    assert units[1].name == "com.example.failed"


def test_parse_macos_vm_stat_computes_available_memory():
    output = """Mach Virtual Memory Statistics: (page size of 4096 bytes)
Pages free:                               1000.
Pages inactive:                           2000.
Pages speculative:                         500.
Pages purgeable:                           250.
Pages active:                             4000.
"""

    values = _parse_macos_vm_stat(output, total_bytes=16 * 1024 * 1024)
    assert values["total"] == 16384
    assert values["available"] == 15000
    assert values["used"] == 1384


def test_parse_macos_swapusage():
    output = "vm.swapusage: total = 1.00G  used = 128.00M  free = 896.00M  (encrypted)"
    values = _parse_macos_swapusage(output)
    assert values["total"] == 1048576
    assert values["used"] == 131072
    assert values["free"] == 917504
