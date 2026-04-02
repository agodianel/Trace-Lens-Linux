#!/usr/bin/env python3
"""Install TraceLens system-wide systemd service (requires root)."""

import os
import sys
from pathlib import Path


def main():
    if os.geteuid() != 0:
        print("This script must be run as root.")
        print("Usage: sudo uv run scripts/install_system_service.py")
        sys.exit(1)

    python = sys.executable
    unit_content = f"""[Unit]
Description=TraceLens Linux Diagnostics Service
After=network.target

[Service]
Type=simple
ExecStart={python} -m tracelens.service --run
Restart=on-failure
RestartSec=30
StandardOutput=journal
StandardError=journal
SyslogIdentifier=tracelens

[Install]
WantedBy=multi-user.target
"""
    unit_path = Path("/etc/systemd/system/tracelens.service")
    unit_path.write_text(unit_content)
    print(f"Installed: {unit_path}")

    os.system("systemctl daemon-reload")
    print("Enable with: sudo systemctl enable --now tracelens.service")


if __name__ == "__main__":
    main()
