"""Settings dashboard page — manage TraceLens configuration from the web UI."""

from __future__ import annotations

import os
from pathlib import Path

from dash import Input, Output, State, dcc, html

from tracelens.config import get_storage_path, load_settings


def layout():
    settings = load_settings()
    storage = get_storage_path()

    # Count cases
    cases_dir = storage / "cases"
    case_count = len(list(cases_dir.iterdir())) if cases_dir.exists() else 0

    # Config file path
    config_file = storage / "config" / "settings.toml"
    config_content = ""
    if config_file.exists():
        try:
            config_content = config_file.read_text()
        except OSError:
            config_content = "(unable to read)"

    # Storage size
    total_size = _dir_size(storage)

    return html.Div(
        [
            html.H2("Settings"),
            # ── Storage Info ──
            html.Div(
                [
                    html.H4("Storage", style={"marginBottom": "12px"}),
                    html.Div(
                        [
                            _info_card("Data Directory", str(storage), "#17a2b8"),
                            _info_card("Total Size", _fmt_bytes(total_size), "#6c757d"),
                            _info_card("Cases", str(case_count), "#28a745"),
                            _info_card("Config File", str(config_file), "#6c757d"),
                        ],
                        style={"display": "flex", "gap": "12px", "flexWrap": "wrap", "marginBottom": "16px"},
                    ),
                ],
                style={
                    "background": "white",
                    "padding": "20px",
                    "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                    "marginBottom": "16px",
                },
            ),
            # ── Current Configuration ──
            html.Div(
                [
                    html.H4("Current Configuration", style={"marginBottom": "12px"}),
                    html.Div(
                        [
                            _config_row("Dashboard Host", settings.dashboard.host),
                            _config_row("Dashboard Port", str(settings.dashboard.port)),
                            _config_row("Default Capture Window", settings.capture.default_window),
                            _config_row("Service Polling Interval", f"{settings.service.polling_interval}s"),
                            _config_row("AI Enabled", "\u2713 Yes" if settings.ai.enabled else "\u2717 No"),
                            _config_row("AI Provider", settings.ai.provider),
                            _config_row("AI API Key", "\u2022" * 10 if settings.ai.api_key else "Not set"),
                        ],
                        style={"marginBottom": "12px"},
                    ),
                    html.H5("Raw settings.toml", style={"marginBottom": "8px", "color": "#6c757d"}),
                    html.Pre(
                        config_content or "(no config file found — using defaults)",
                        style={
                            "background": "#1e1e1e",
                            "color": "#d4d4d4",
                            "padding": "12px",
                            "borderRadius": "6px",
                            "fontSize": "12px",
                            "maxHeight": "300px",
                            "overflow": "auto",
                        },
                    ),
                ],
                style={
                    "background": "white",
                    "padding": "20px",
                    "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                    "marginBottom": "16px",
                },
            ),
            # ── Environment ──
            html.Div(
                [
                    html.H4("Environment", style={"marginBottom": "12px"}),
                    html.Div(
                        [
                            _config_row("TRACELENS_DATA_DIR", os.environ.get("TRACELENS_DATA_DIR", "(not set)")),
                            _config_row(
                                "ANTHROPIC_API_KEY",
                                "\u2022" * 10 if os.environ.get("ANTHROPIC_API_KEY") else "(not set)",
                            ),
                        ]
                    ),
                ],
                style={
                    "background": "white",
                    "padding": "20px",
                    "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                    "marginBottom": "16px",
                },
            ),
            # ── Quick Links ──
            html.Div(
                [
                    html.H4("Quick Links", style={"marginBottom": "12px"}),
                    html.Div(
                        [
                            dcc.Link(
                                "\u2699 AI Configuration",
                                href="/ai",
                                style=_link_style(),
                            ),
                            dcc.Link(
                                "\U0001f4ca Dashboard",
                                href="/",
                                style=_link_style(),
                            ),
                            dcc.Link(
                                "\U0001f5c2 Reports",
                                href="/reports",
                                style=_link_style(),
                            ),
                            dcc.Link(
                                "\U0001f50d Case Diff",
                                href="/diff",
                                style=_link_style(),
                            ),
                        ],
                        style={"display": "flex", "gap": "12px", "flexWrap": "wrap"},
                    ),
                ],
                style={
                    "background": "white",
                    "padding": "20px",
                    "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                    "marginBottom": "16px",
                },
            ),
        ]
    )


def register_callbacks(app):
    # Settings page is mostly static — no dynamic callbacks needed
    pass


# ── Helpers ──────────────────────────────────────────────────


def _info_card(label: str, value: str, color: str) -> html.Div:
    return html.Div(
        [
            html.Div(label, style={"fontSize": "11px", "color": "#6c757d", "marginBottom": "2px"}),
            html.Div(
                value,
                style={
                    "fontSize": "13px",
                    "fontWeight": "bold",
                    "wordBreak": "break-all",
                    "fontFamily": "monospace",
                    "color": color,
                },
            ),
        ],
        style={
            "background": "#f8f9fa",
            "padding": "10px 14px",
            "borderRadius": "6px",
            "flex": "1",
            "minWidth": "180px",
        },
    )


def _config_row(key: str, value: str) -> html.Div:
    return html.Div(
        [
            html.Span(
                key,
                style={
                    "fontWeight": "bold",
                    "fontSize": "13px",
                    "display": "inline-block",
                    "width": "240px",
                    "color": "#495057",
                },
            ),
            html.Span(
                value,
                style={"fontSize": "13px", "fontFamily": "monospace"},
            ),
        ],
        style={"padding": "4px 0", "borderBottom": "1px solid #f0f0f0"},
    )


def _link_style() -> dict:
    return {
        "display": "inline-block",
        "padding": "8px 16px",
        "background": "#f8f9fa",
        "borderRadius": "6px",
        "textDecoration": "none",
        "color": "#17a2b8",
        "fontWeight": "bold",
        "fontSize": "13px",
    }


def _dir_size(path: Path) -> int:
    total = 0
    try:
        for f in path.rglob("*"):
            if f.is_file():
                total += f.stat().st_size
    except OSError:
        pass
    return total


def _fmt_bytes(n: int) -> str:
    if n >= 1_073_741_824:
        return f"{n / 1_073_741_824:.1f} GB"
    if n >= 1_048_576:
        return f"{n / 1_048_576:.1f} MB"
    if n >= 1024:
        return f"{n / 1024:.0f} KB"
    return f"{n} B"
