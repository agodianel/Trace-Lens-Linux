"""Case and capture schemas."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field


class CaseMetadata(BaseModel):
    case_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    hostname: str = ""
    kernel: str = ""
    boot_id: str = ""
    capture_window_start: datetime | None = None
    capture_window_end: datetime | None = None
    tags: list[str] = Field(default_factory=list)
    unit_filter: str | None = None
    boot_filter: str | None = None
    distro: str = ""


class CaseIndex(BaseModel):
    cases: list[CaseSummary] = Field(default_factory=list)


class CaseSummary(BaseModel):
    case_id: str
    created_at: datetime
    path: str
    hostname: str = ""
    tags: list[str] = Field(default_factory=list)
    finding_count: int = 0
    max_severity: str = "info"
