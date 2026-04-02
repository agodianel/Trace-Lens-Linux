"""Configuration management for TraceLens."""

from __future__ import annotations

import os
from pathlib import Path

from tracelens.schemas.settings import AISettings, Settings
from tracelens.utils.platform import get_default_storage_path

_CONFIG_FILENAME = "settings.toml"


def get_storage_path() -> Path:
    env = os.environ.get("TRACELENS_DATA_DIR")
    if env:
        return Path(env)
    return get_default_storage_path()


def load_settings() -> Settings:
    storage = get_storage_path()
    config_file = storage / "config" / _CONFIG_FILENAME
    if config_file.exists():
        try:
            import tomllib

            with open(config_file, "rb") as f:
                data = tomllib.load(f)
            return Settings(**data, storage_path=storage)
        except Exception:
            pass
    return Settings(storage_path=storage)


def get_ai_settings() -> AISettings:
    settings = load_settings()
    return settings.ai


def ensure_dirs(settings: Settings) -> None:
    base = settings.storage_path
    for subdir in ["config", "cases", "cache", "state", "logs"]:
        (base / subdir).mkdir(parents=True, exist_ok=True)
