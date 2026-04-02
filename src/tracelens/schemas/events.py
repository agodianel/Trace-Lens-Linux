"""Event schemas for normalized collector outputs."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class Priority(str, Enum):
    EMERG = "emerg"
    ALERT = "alert"
    CRIT = "crit"
    ERR = "err"
    WARNING = "warning"
    NOTICE = "notice"
    INFO = "info"
    DEBUG = "debug"


class JournalEvent(BaseModel):
    timestamp: datetime
    priority: Priority = Priority.INFO
    unit: str = ""
    message: str = ""
    boot_id: str = ""
    pid: int | None = None
    hostname: str = ""
    syslog_identifier: str = ""

    def severity_rank(self) -> int:
        order = [
            Priority.EMERG,
            Priority.ALERT,
            Priority.CRIT,
            Priority.ERR,
            Priority.WARNING,
            Priority.NOTICE,
            Priority.INFO,
            Priority.DEBUG,
        ]
        try:
            return order.index(self.priority)
        except ValueError:
            return 7


class KernelEvent(BaseModel):
    timestamp: datetime | None = None
    facility: str = "kern"
    level: str = ""
    message: str = ""
    raw: str = ""


class ServiceUnit(BaseModel):
    name: str
    load_state: str = ""
    active_state: str = ""
    sub_state: str = ""
    description: str = ""
    fragment_path: str = ""
    recent_logs: list[str] = Field(default_factory=list)
    restart_count: int | None = None


class ProcessInfo(BaseModel):
    pid: int
    user: str = ""
    cpu_percent: float = 0.0
    mem_percent: float = 0.0
    vsz_kb: int = 0
    rss_kb: int = 0
    command: str = ""


class ResourceSnapshot(BaseModel):
    timestamp: datetime
    load_1: float = 0.0
    load_5: float = 0.0
    load_15: float = 0.0
    mem_total_kb: int = 0
    mem_available_kb: int = 0
    mem_used_kb: int = 0
    swap_total_kb: int = 0
    swap_used_kb: int = 0
    filesystems: list[FilesystemUsage] = Field(default_factory=list)


class FilesystemUsage(BaseModel):
    device: str
    mountpoint: str
    total_kb: int = 0
    used_kb: int = 0
    available_kb: int = 0
    use_percent: float = 0.0


# Fix forward reference
ResourceSnapshot.model_rebuild()


class BootSession(BaseModel):
    boot_id: str
    boot_time: datetime | None = None
    shutdown_time: datetime | None = None
    is_current: bool = False
    kernel_version: str = ""


class PackageChange(BaseModel):
    timestamp: datetime
    action: str = ""  # installed, upgraded, removed
    package: str = ""
    old_version: str = ""
    new_version: str = ""
