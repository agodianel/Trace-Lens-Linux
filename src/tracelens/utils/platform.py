"""Platform and distro detection helpers."""

from __future__ import annotations

import platform as py_platform
from pathlib import Path

from tracelens.utils.subprocess import cmd_available, run_cmd


def get_os_family() -> str:
    system = py_platform.system().lower()
    if system == "darwin":
        return "macos"
    if system == "linux":
        return "linux"
    return system or "unknown"


def is_linux() -> bool:
    return get_os_family() == "linux"


def is_macos() -> bool:
    return get_os_family() == "macos"


def get_default_storage_path() -> Path:
    if is_macos():
        return Path.home() / "Library" / "Application Support" / "TraceLens"
    return Path.home() / ".local" / "share" / "tracelens"


def read_os_release() -> dict[str, str]:
    path = Path("/etc/os-release")
    if not path.exists():
        return {}

    data: dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        data[key] = value.strip().strip('"')
    return data


def get_distro_name() -> str:
    if is_macos():
        product_name = _read_command_output(["sw_vers", "-productName"])
        product_version = _read_command_output(["sw_vers", "-productVersion"])
        if product_name and product_version:
            return f"{product_name} {product_version}"
        version = py_platform.mac_ver()[0]
        return f"macOS {version}" if version else "macOS"

    os_release = read_os_release()
    return os_release.get("PRETTY_NAME") or os_release.get("NAME", "Linux")


def detect_init_system() -> str:
    if is_macos():
        return "launchd"

    if Path("/run/systemd/system").exists() and cmd_available("systemctl"):
        return "systemd"

    pid1 = Path("/proc/1/comm")
    if pid1.exists():
        name = pid1.read_text().strip().lower()
        if name:
            return name

    return "unknown"


def supports_systemd() -> bool:
    return detect_init_system() == "systemd" and cmd_available("journalctl") and cmd_available("systemctl")


def supports_launchd() -> bool:
    return is_macos() and cmd_available("launchctl")


def supports_macos_unified_log() -> bool:
    return is_macos() and cmd_available("log")


def detect_package_manager() -> str:
    if is_macos():
        known = ["brew", "port"]
    else:
        known = [
            "pacman",
            "apt",
            "dnf",
            "yum",
            "zypper",
            "apk",
            "xbps-install",
            "emerge",
            "nix-env",
            "brew",
        ]
    for name in known:
        if cmd_available(name):
            return name
    return "unknown"


def read_current_boot_id() -> str:
    if is_macos():
        result = run_cmd(["sysctl", "-n", "kern.bootsessionuuid"])
        if result.returncode == 0:
            return result.stdout.strip()
        return ""

    boot_id_path = Path("/proc/sys/kernel/random/boot_id")
    if boot_id_path.exists():
        return boot_id_path.read_text().strip()

    result = run_cmd(["cat", "/proc/sys/kernel/random/boot_id"])
    if result.returncode == 0:
        return result.stdout.strip()
    return ""


def _read_command_output(args: list[str]) -> str:
    result = run_cmd(args)
    if result.returncode == 0:
        return result.stdout.strip()
    return ""
