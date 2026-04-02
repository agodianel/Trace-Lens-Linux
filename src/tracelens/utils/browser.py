"""Browser launch utilities."""

from __future__ import annotations

import webbrowser


def open_dashboard(host: str = "127.0.0.1", port: int = 8765) -> None:
    url = f"http://{host}:{port}"
    webbrowser.open(url)
