"""Kernel / Hardware dashboard page."""

from __future__ import annotations

import os
import platform
import re
from collections import Counter
from pathlib import Path

import plotly.graph_objects as go
from dash import Input, Output, dcc, html

from tracelens.collectors.dmesg import collect_dmesg, detect_hardware_errors, detect_oom_events
from tracelens.utils.subprocess import run_cmd


def layout():
    return html.Div(
        [
            html.H2("Kernel & Hardware"),
            html.Button(
                "Refresh",
                id="kernel-refresh",
                n_clicks=0,
                style={"padding": "6px 16px", "cursor": "pointer", "marginBottom": "16px"},
            ),
            dcc.Loading(html.Div(id="kernel-content")),
        ]
    )


def register_callbacks(app):
    @app.callback(
        Output("kernel-content", "children"),
        Input("kernel-refresh", "n_clicks"),
    )
    def update_kernel(n_clicks):
        sections: list = []

        # ── System & Kernel info ──
        sections.append(_build_system_info())

        # ── CPU info ──
        cpu_info = _get_cpu_info()
        if cpu_info:
            sections.append(_build_section("CPU", cpu_info))

        # ── Memory overview ──
        mem_info = _get_memory_info()
        if mem_info:
            sections.append(_build_section("Memory", mem_info))

        # ── Kernel modules ──
        modules = _get_loaded_modules()
        if modules is not None:
            sections.append(_build_modules_section(modules))

        # ── Key kernel parameters ──
        params = _get_kernel_params()
        if params:
            sections.append(_build_sysctl_section(params))

        # ── dmesg analysis ──
        try:
            events = collect_dmesg()
        except Exception as e:
            sections.append(html.Div(f"Error collecting dmesg: {e}", style={"color": "red"}))
            return html.Div(sections)

        if events:
            sections.append(_build_dmesg_section(events))

        return html.Div(sections)


# ── System info ──────────────────────────────────────────────


def _build_system_info() -> html.Div:
    uname = platform.uname()
    uptime = _get_uptime()
    boot_time = _get_boot_time_str()

    items = [
        ("Kernel", f"{uname.release}"),
        ("Version", uname.version[:120] if uname.version else ""),
        ("Architecture", uname.machine),
        ("Hostname", uname.node),
        ("OS", _get_os_pretty_name() or f"{uname.system}"),
    ]
    if boot_time:
        items.append(("Boot Time", boot_time))
    if uptime:
        items.append(("Uptime", uptime))

    cards = []
    for label, val in items:
        if val:
            cards.append(
                html.Div(
                    [
                        html.Div(label, style={"fontSize": "11px", "color": "#6c757d", "marginBottom": "2px"}),
                        html.Div(
                            val,
                            style={"fontSize": "14px", "fontWeight": "bold", "wordBreak": "break-word"},
                        ),
                    ],
                    style={
                        "background": "white",
                        "padding": "12px 16px",
                        "borderRadius": "8px",
                        "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                        "minWidth": "160px",
                        "flex": "1",
                    },
                )
            )

    return html.Div(
        [
            html.H3("System Information", style={"marginBottom": "12px"}),
            html.Div(cards, style={"display": "flex", "gap": "12px", "flexWrap": "wrap", "marginBottom": "20px"}),
        ]
    )


def _get_os_pretty_name() -> str:
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return ""


def _get_uptime() -> str:
    try:
        raw = Path("/proc/uptime").read_text().strip()
        secs = float(raw.split()[0])
        days = int(secs // 86400)
        hours = int((secs % 86400) // 3600)
        mins = int((secs % 3600) // 60)
        parts = []
        if days:
            parts.append(f"{days}d")
        if hours:
            parts.append(f"{hours}h")
        parts.append(f"{mins}m")
        return " ".join(parts)
    except (OSError, ValueError):
        return ""


def _get_boot_time_str() -> str:
    result = run_cmd(["uptime", "-s"])
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()
    return ""


# ── CPU info ─────────────────────────────────────────────────


def _get_cpu_info() -> dict[str, str]:
    info: dict[str, str] = {}
    try:
        text = Path("/proc/cpuinfo").read_text()
        for line in text.splitlines():
            if ":" not in line:
                continue
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip()
            if key == "model name" and "Model" not in info:
                info["Model"] = val
            elif key == "cpu MHz" and "Frequency" not in info:
                try:
                    info["Frequency"] = f"{float(val):.0f} MHz"
                except ValueError:
                    pass
            elif key == "cache size" and "Cache" not in info:
                info["Cache"] = val
        # Count cores
        cores = text.count("processor\t:")
        if cores:
            info["Cores"] = str(cores)
    except OSError:
        pass

    # CPU governor
    gov_path = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
    if gov_path.exists():
        try:
            info["Governor"] = gov_path.read_text().strip()
        except OSError:
            pass

    return info


# ── Memory info ──────────────────────────────────────────────


def _get_memory_info() -> dict[str, str]:
    info: dict[str, str] = {}
    try:
        raw: dict[str, int] = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            if ":" not in line:
                continue
            key, _, val = line.partition(":")
            val = val.strip().replace(" kB", "")
            try:
                raw[key.strip()] = int(val)
            except ValueError:
                pass

        def _fmt(kb: int) -> str:
            if kb >= 1_048_576:
                return f"{kb / 1_048_576:.1f} GB"
            return f"{kb // 1024} MB"

        if "MemTotal" in raw:
            info["Total"] = _fmt(raw["MemTotal"])
        avail = raw.get("MemAvailable", raw.get("MemFree", 0))
        if avail:
            info["Available"] = _fmt(avail)
        if "MemTotal" in raw and avail:
            used = raw["MemTotal"] - avail
            pct = used * 100 / raw["MemTotal"] if raw["MemTotal"] else 0
            info["Used"] = f"{_fmt(used)} ({pct:.0f}%)"
        if raw.get("SwapTotal"):
            swap_used = raw["SwapTotal"] - raw.get("SwapFree", 0)
            info["Swap"] = f"{_fmt(swap_used)} / {_fmt(raw['SwapTotal'])}"
        if "HugePages_Total" in raw and raw["HugePages_Total"]:
            info["HugePages"] = f"{raw['HugePages_Free']}/{raw['HugePages_Total']} free"
    except OSError:
        pass
    return info


# ── Kernel modules ───────────────────────────────────────────


def _get_loaded_modules() -> list[tuple[str, str]] | None:
    try:
        lines = Path("/proc/modules").read_text().strip().splitlines()
    except OSError:
        return None
    modules = []
    for line in lines:
        parts = line.split()
        if len(parts) >= 2:
            modules.append((parts[0], parts[1]))
    modules.sort(key=lambda m: m[0])
    return modules


def _build_modules_section(modules: list[tuple[str, str]]) -> html.Div:
    return html.Div(
        [
            html.H3(f"Loaded Kernel Modules ({len(modules)})", style={"marginBottom": "8px"}),
            html.Div(
                [
                    html.Span(
                        name,
                        title=f"Size: {size}",
                        style={
                            "display": "inline-block",
                            "background": "#e9ecef",
                            "padding": "2px 8px",
                            "borderRadius": "4px",
                            "fontSize": "12px",
                            "margin": "2px",
                            "cursor": "default",
                        },
                    )
                    for name, size in modules[:200]
                ],
                style={
                    "background": "white",
                    "padding": "12px",
                    "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.08)",
                    "maxHeight": "200px",
                    "overflow": "auto",
                },
            ),
        ],
        style={"marginBottom": "20px"},
    )


# ── Kernel parameters ───────────────────────────────────────


def _get_kernel_params() -> dict[str, str]:
    keys = [
        "kernel.hostname",
        "kernel.osrelease",
        "kernel.panic",
        "kernel.panic_on_oops",
        "kernel.shmmax",
        "vm.swappiness",
        "vm.overcommit_memory",
        "vm.dirty_ratio",
        "vm.dirty_background_ratio",
        "net.ipv4.ip_forward",
        "net.ipv4.tcp_syncookies",
        "fs.file-max",
        "fs.inotify.max_user_watches",
        "kernel.randomize_va_space",
    ]
    params: dict[str, str] = {}
    for key in keys:
        result = run_cmd(["sysctl", "-n", key], timeout=3)
        if result.returncode == 0 and result.stdout.strip():
            params[key] = result.stdout.strip()
    return params


def _build_sysctl_section(params: dict[str, str]) -> html.Div:
    rows = []
    for key, val in params.items():
        rows.append(
            html.Tr(
                [
                    html.Td(
                        key,
                        style={"fontFamily": "monospace", "fontSize": "13px", "padding": "6px 12px"},
                    ),
                    html.Td(
                        val,
                        style={
                            "fontFamily": "monospace",
                            "fontSize": "13px",
                            "padding": "6px 12px",
                            "fontWeight": "bold",
                        },
                    ),
                ],
                style={"borderBottom": "1px solid #e9ecef"},
            )
        )

    return html.Div(
        [
            html.H3("Key Kernel Parameters", style={"marginBottom": "8px"}),
            html.Table(
                [
                    html.Thead(
                        html.Tr(
                            [html.Th("Parameter"), html.Th("Value")],
                            style={"background": "#f6f8fa", "fontSize": "12px"},
                        )
                    ),
                    html.Tbody(rows),
                ],
                style={
                    "width": "100%",
                    "borderCollapse": "collapse",
                    "background": "white",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.08)",
                    "borderRadius": "6px",
                },
            ),
        ],
        style={"marginBottom": "20px"},
    )


# ── dmesg analysis ──────────────────────────────────────────


def _build_dmesg_section(events: list) -> html.Div:
    oom = detect_oom_events(events)
    hw_errors = detect_hardware_errors(events)
    warnings = [e for e in events if e.level in ("err", "crit", "warning")]

    parts: list = []

    # Stats cards
    parts.append(
        html.Div(
            [
                _card("Total Messages", str(len(events)), "#17a2b8"),
                _card("Warnings/Errors", str(len(warnings)), "#ffc107" if warnings else "#28a745"),
                _card("OOM Events", str(len(oom)), "#dc3545" if oom else "#28a745"),
                _card("Hardware Errors", str(len(hw_errors)), "#dc3545" if hw_errors else "#28a745"),
            ],
            style={"display": "flex", "gap": "16px", "flexWrap": "wrap", "marginBottom": "20px"},
        )
    )

    # OOM
    if oom:
        parts.append(
            html.Div(
                [
                    html.H4("OOM Killer Events", style={"color": "#dc3545"}),
                    *[
                        html.Div(
                            [
                                html.Code(e.message[:300]),
                                html.P(
                                    f"Time: {e.timestamp}" if e.timestamp else "",
                                    style={"fontSize": "12px", "color": "#6c757d"},
                                ),
                            ],
                            style={
                                "background": "#fff5f5",
                                "padding": "8px 12px",
                                "borderRadius": "4px",
                                "marginBottom": "8px",
                                "borderLeft": "3px solid #dc3545",
                            },
                        )
                        for e in oom[:10]
                    ],
                ],
                style={"marginBottom": "16px"},
            )
        )

    # Hardware errors
    if hw_errors:
        parts.append(
            html.Div(
                [
                    html.H4("Hardware Errors", style={"color": "#e74c3c"}),
                    *[
                        html.Div(
                            html.Code(e.message[:300]),
                            style={
                                "background": "#fff8e1",
                                "padding": "8px 12px",
                                "borderRadius": "4px",
                                "marginBottom": "6px",
                                "borderLeft": "3px solid #ffc107",
                            },
                        )
                        for e in hw_errors[:10]
                    ],
                ],
                style={"marginBottom": "16px"},
            )
        )

    # Level distribution
    level_counts = Counter(e.level for e in events)
    if level_counts:
        levels = ["crit", "err", "warning", "info"]
        counts = [level_counts.get(lv, 0) for lv in levels]
        colors = ["#dc3545", "#e74c3c", "#f39c12", "#2ecc71"]
        fig = go.Figure(go.Bar(x=levels, y=counts, marker_color=colors))
        fig.update_layout(title="Message Level Distribution", height=300, margin=dict(t=40, b=40, l=50, r=20))
        parts.append(dcc.Graph(figure=fig))

    # Recent warnings/errors
    if warnings:
        parts.append(
            html.Div(
                [
                    html.H4("Recent Warnings & Errors"),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(
                                        e.level,
                                        style={
                                            "color": "#dc3545" if e.level in ("err", "crit") else "#f39c12",
                                            "fontWeight": "bold",
                                            "marginRight": "8px",
                                            "fontSize": "12px",
                                        },
                                    ),
                                    html.Span(e.message[:200], style={"fontSize": "13px"}),
                                ],
                                style={"padding": "4px 0", "borderBottom": "1px solid #f0f0f0"},
                            )
                            for e in warnings[-30:]
                        ],
                        style={
                            "background": "white",
                            "padding": "12px",
                            "borderRadius": "6px",
                            "boxShadow": "0 1px 3px rgba(0,0,0,0.08)",
                            "maxHeight": "400px",
                            "overflow": "auto",
                        },
                    ),
                ]
            )
        )

    return html.Div(
        [html.H3("Kernel Messages (dmesg)", style={"marginBottom": "12px"}), *parts],
        style={"marginBottom": "20px"},
    )


# ── Helpers ──────────────────────────────────────────────────


def _build_section(title: str, info: dict[str, str]) -> html.Div:
    rows = []
    for key, val in info.items():
        rows.append(
            html.Tr(
                [
                    html.Td(key, style={"fontWeight": "bold", "padding": "6px 12px", "fontSize": "13px"}),
                    html.Td(
                        val,
                        style={"padding": "6px 12px", "fontSize": "13px", "fontFamily": "monospace"},
                    ),
                ],
                style={"borderBottom": "1px solid #e9ecef"},
            )
        )
    return html.Div(
        [
            html.H3(title, style={"marginBottom": "8px"}),
            html.Table(
                html.Tbody(rows),
                style={
                    "width": "100%",
                    "borderCollapse": "collapse",
                    "background": "white",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.08)",
                    "borderRadius": "6px",
                },
            ),
        ],
        style={"marginBottom": "20px"},
    )


def _card(title: str, value: str, color: str) -> html.Div:
    return html.Div(
        [
            html.Div(value, style={"fontSize": "24px", "fontWeight": "bold", "color": color}),
            html.Div(title, style={"fontSize": "12px", "color": "#6c757d"}),
        ],
        style={
            "background": "white",
            "padding": "16px 24px",
            "borderRadius": "8px",
            "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
            "textAlign": "center",
            "minWidth": "120px",
        },
    )
