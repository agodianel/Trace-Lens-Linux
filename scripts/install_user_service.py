#!/usr/bin/env python3
"""Install TraceLens user systemd service."""

import sys
from pathlib import Path


def main():
    unit_dir = Path.home() / ".config" / "systemd" / "user"
    unit_dir.mkdir(parents=True, exist_ok=True)

    python = sys.executable
    unit_content = f"""[Unit]
Description=TraceLens Linux Diagnostics Service (User)
After=default.target

[Service]
Type=simple
ExecStart={python} -m tracelens.service --run
Restart=on-failure
RestartSec=30
StandardOutput=journal
StandardError=journal
SyslogIdentifier=tracelens

[Install]
WantedBy=default.target
"""
    unit_path = unit_dir / "tracelens.service"
    unit_path.write_text(unit_content)
    print(f"Installed: {unit_path}")
    print("Enable with: systemctl --user enable --now tracelens.service")


if __name__ == "__main__":
    main()
