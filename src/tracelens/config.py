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


def save_ai_settings(*, enabled: bool, provider: str, api_key: str = "") -> Path:
    """Write AI section to settings.toml, preserving other sections."""
    storage = get_storage_path()
    config_dir = storage / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    config_file = config_dir / _CONFIG_FILENAME

    # Read existing content or start fresh
    lines: list[str] = []
    if config_file.exists():
        lines = config_file.read_text().splitlines()

    # Remove existing [ai] section
    new_lines: list[str] = []
    in_ai = False
    for line in lines:
        stripped = line.strip()
        if stripped == "[ai]":
            in_ai = True
            continue
        if in_ai and stripped.startswith("["):
            in_ai = False
        if not in_ai:
            new_lines.append(line)

    # Remove trailing blank lines
    while new_lines and not new_lines[-1].strip():
        new_lines.pop()

    # Append [ai] section
    if new_lines:
        new_lines.append("")
    new_lines.append("[ai]")
    new_lines.append(f"enabled = {'true' if enabled else 'false'}")
    new_lines.append(f'provider = "{provider}"')
    if api_key:
        new_lines.append(f'api_key = "{api_key}"')
    new_lines.append("")

    config_file.write_text("\n".join(new_lines))
    return config_file
