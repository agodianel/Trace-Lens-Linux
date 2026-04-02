"""Configuration schema."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


class DashboardSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 8765


class CaptureSettings(BaseModel):
    default_window: str = "6h"


class ServiceSettings(BaseModel):
    polling_interval: int = 300


class AISettings(BaseModel):
    enabled: bool = False
    provider: str = "none"
    api_key: str = ""


class Settings(BaseModel):
    dashboard: DashboardSettings = Field(default_factory=DashboardSettings)
    capture: CaptureSettings = Field(default_factory=CaptureSettings)
    service: ServiceSettings = Field(default_factory=ServiceSettings)
    ai: AISettings = Field(default_factory=AISettings)
    storage_path: Path = Path.home() / ".local" / "share" / "tracelens"
