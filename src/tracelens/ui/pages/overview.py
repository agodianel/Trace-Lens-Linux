"""Overview dashboard page — system status and quick actions."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import plotly.graph_objects as go
from dash import Input, Output, dcc, html, no_update

from tracelens.collectors.boot import get_distro, get_hostname, get_kernel_version
from tracelens.collectors.resources import collect_resources
from tracelens.collectors.systemd_units import collect_failed_units
from tracelens.storage import list_cases


def _tracelens_bin() -> str:
    """Return the path to the tracelens entry-point script."""
    return str(Path(sys.executable).parent / "tracelens")


def layout():
    hostname = get_hostname()
    kernel = get_kernel_version()
    distro = get_distro()

    try:
        resources = collect_resources()
        mem_pct = ((resources.mem_used_kb / resources.mem_total_kb) * 100) if resources.mem_total_kb else 0
    except Exception:
        resources = None
        mem_pct = 0

    try:
        failed = collect_failed_units()
    except Exception:
        failed = []

    cases = list_cases()[:10]

    # Build cards
    cards = []
    cards.append(_card("Host", hostname or "unknown", "#17a2b8"))
    cards.append(_card("Kernel", kernel or "unknown", "#6f42c1"))
    cards.append(_card("Failed Services", str(len(failed)), "#dc3545" if failed else "#28a745"))

    if resources:
        load_str = f"{resources.load_1:.1f} / {resources.load_5:.1f} / {resources.load_15:.1f}"
        cards.append(_card("Load", load_str, "#fd7e14"))
        if mem_pct > 90:
            mem_color = "#dc3545"
        elif mem_pct > 75:
            mem_color = "#ffc107"
        else:
            mem_color = "#28a745"
        cards.append(_card("Memory", f"{mem_pct:.0f}% used", mem_color))

    # Quick actions
    quick_actions = html.Div(
        [
            html.H3("Quick Actions", style={"marginBottom": "12px"}),
            html.Div(
                [
                    html.Button(
                        "Capture Now",
                        id="overview-capture-btn",
                        n_clicks=0,
                        style=_action_btn("#17a2b8"),
                    ),
                    html.Button(
                        "Diagnose Live",
                        id="overview-diagnose-btn",
                        n_clicks=0,
                        style=_action_btn("#fd7e14"),
                    ),
                    html.Button(
                        "Run Doctor",
                        id="overview-doctor-btn",
                        n_clicks=0,
                        style=_action_btn("#6f42c1"),
                    ),
                ],
                style={"display": "flex", "gap": "12px", "flexWrap": "wrap"},
            ),
            dcc.Loading(html.Div(id="overview-action-result", style={"marginTop": "12px"})),
        ],
        style={
            "background": "white",
            "padding": "20px",
            "borderRadius": "8px",
            "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
            "marginTop": "24px",
        },
    )

    # Failed services list
    failed_section = []
    if failed:
        failed_section = [
            html.Div(
                [
                    html.H3("Failed Services", style={"color": "#dc3545"}),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Strong(f.name, style={"color": "#dc3545"}),
                                    html.Span(
                                        f"  {f.description}" if f.description else "",
                                        style={"color": "#6c757d", "marginLeft": "8px", "fontSize": "13px"},
                                    ),
                                ],
                                style={
                                    "padding": "8px 12px",
                                    "background": "#fff5f5",
                                    "borderLeft": "3px solid #dc3545",
                                    "borderRadius": "4px",
                                    "marginBottom": "6px",
                                },
                            )
                            for f in failed
                        ]
                    ),
                ],
                style={
                    "background": "white",
                    "padding": "20px",
                    "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                    "marginTop": "24px",
                },
            ),
        ]

    # Disk usage chart
    disk_chart = html.Div()
    if resources and resources.filesystems:
        fig = go.Figure()
        for fs in resources.filesystems:
            if fs.use_percent > 90:
                bar_color = "#dc3545"
            elif fs.use_percent > 80:
                bar_color = "#ffc107"
            else:
                bar_color = "#28a745"
            fig.add_trace(
                go.Bar(
                    x=[fs.mountpoint],
                    y=[fs.use_percent],
                    name=fs.mountpoint,
                    marker_color=bar_color,
                )
            )
        fig.update_layout(
            title="Filesystem Usage",
            yaxis_title="Usage %",
            yaxis=dict(range=[0, 100]),
            showlegend=False,
            height=300,
            margin=dict(t=40, b=40, l=50, r=20),
        )
        disk_chart = html.Div(
            [
                dcc.Graph(figure=fig),
            ],
            style={
                "background": "white",
                "padding": "12px",
                "borderRadius": "8px",
                "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                "marginTop": "24px",
            },
        )

    # Recent cases — clickable rows
    cases_section = []
    if cases:
        case_rows = []
        for c in cases:
            sev_c = _sev_color(c.max_severity)
            case_rows.append(
                dcc.Link(
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Strong(c.case_id, style={"fontSize": "15px"}),
                                    html.Span(
                                        c.created_at.strftime("%Y-%m-%d %H:%M"),
                                        style={"color": "#6c757d", "marginLeft": "12px", "fontSize": "13px"},
                                    ),
                                ]
                            ),
                            html.Div(
                                [
                                    html.Span(
                                        f"{c.finding_count} findings",
                                        style={"marginRight": "12px", "fontSize": "13px"},
                                    ),
                                    html.Span(
                                        c.max_severity.upper(),
                                        style={
                                            "background": sev_c,
                                            "color": "white",
                                            "padding": "2px 8px",
                                            "borderRadius": "4px",
                                            "fontSize": "11px",
                                            "fontWeight": "bold",
                                        },
                                    ),
                                ],
                                style={"marginTop": "4px"},
                            ),
                        ],
                        style={
                            "padding": "12px 16px",
                            "borderLeft": f"4px solid {sev_c}",
                            "background": "white",
                            "marginBottom": "6px",
                            "borderRadius": "4px",
                            "boxShadow": "0 1px 2px rgba(0,0,0,0.06)",
                            "cursor": "pointer",
                            "transition": "box-shadow 0.2s",
                        },
                    ),
                    href="/reports",
                    style={"textDecoration": "none", "color": "inherit"},
                )
            )
        cases_section = [
            html.Div(
                [
                    html.Div(
                        [
                            html.H3("Recent Cases", style={"display": "inline-block", "margin": "0"}),
                            dcc.Link(
                                "View All \u2192",
                                href="/reports",
                                style={
                                    "float": "right",
                                    "color": "#17a2b8",
                                    "fontSize": "14px",
                                    "textDecoration": "none",
                                    "marginTop": "6px",
                                },
                            ),
                        ]
                    ),
                    html.Div(case_rows, style={"marginTop": "12px"}),
                ],
                style={
                    "background": "#f8f9fa",
                    "padding": "20px",
                    "borderRadius": "8px",
                    "marginTop": "24px",
                },
            ),
        ]

    return html.Div(
        [
            html.H2("System Overview"),
            html.P(distro or "", style={"color": "#6c757d"}),
            html.Div(cards, style={"display": "flex", "gap": "16px", "flexWrap": "wrap"}),
            quick_actions,
            *failed_section,
            disk_chart,
            *cases_section,
        ]
    )


def _card(title: str, value: str, color: str) -> html.Div:
    return html.Div(
        [
            html.Div(
                title,
                style={"fontSize": "12px", "color": "#6c757d", "textTransform": "uppercase"},
            ),
            html.Div(
                value,
                style={"fontSize": "20px", "fontWeight": "bold", "color": color},
            ),
        ],
        style={
            "background": "white",
            "padding": "16px 24px",
            "borderRadius": "8px",
            "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
            "minWidth": "160px",
            "borderTop": f"3px solid {color}",
        },
    )


def _action_btn(color: str) -> dict:
    return {
        "padding": "10px 24px",
        "cursor": "pointer",
        "borderRadius": "6px",
        "border": f"2px solid {color}",
        "background": "white",
        "color": color,
        "fontSize": "14px",
        "fontWeight": "bold",
    }


def _sev_color(sev: str) -> str:
    return {
        "critical": "#dc3545",
        "warning": "#ffc107",
        "info": "#17a2b8",
        "ok": "#28a745",
    }.get(sev, "#6c757d")


def register_callbacks(app):
    @app.callback(
        Output("overview-action-result", "children"),
        Input("overview-capture-btn", "n_clicks"),
        Input("overview-diagnose-btn", "n_clicks"),
        Input("overview-doctor-btn", "n_clicks"),
        prevent_initial_call=True,
    )
    def run_quick_action(cap_clicks, diag_clicks, doc_clicks):
        import re as _re

        import dash

        trigger = dash.ctx.triggered_id
        if trigger == "overview-capture-btn":
            args = ["capture", "--since", "1 hour ago"]
        elif trigger == "overview-diagnose-btn":
            args = ["diagnose", "--since", "1 hour ago"]
        elif trigger == "overview-doctor-btn":
            args = ["doctor"]
        else:
            return no_update

        try:
            result = subprocess.run(
                [_tracelens_bin(), *args],
                capture_output=True,
                text=True,
                timeout=120,
            )
            output = result.stdout + result.stderr
            output = _re.sub(r"\x1b\[[0-9;]*m", "", output)
            success = result.returncode == 0
            icon = "\u2713" if success else "\u2717"
            return html.Div(
                [
                    html.Span(
                        f"{icon} tracelens {' '.join(args)}",
                        style={
                            "color": "#28a745" if success else "#dc3545",
                            "fontWeight": "bold",
                            "fontFamily": "monospace",
                        },
                    ),
                    html.Pre(
                        output[-2000:] if output else "(no output)",
                        style={
                            "background": "#1e1e1e",
                            "color": "#d4d4d4",
                            "padding": "12px",
                            "borderRadius": "6px",
                            "fontSize": "12px",
                            "maxHeight": "250px",
                            "overflow": "auto",
                            "marginTop": "8px",
                            "whiteSpace": "pre-wrap",
                        },
                    ),
                ]
            )
        except subprocess.TimeoutExpired:
            return html.Span("Command timed out.", style={"color": "#dc3545"})
        except Exception as e:
            return html.Span(f"Error: {e}", style={"color": "#dc3545"})
