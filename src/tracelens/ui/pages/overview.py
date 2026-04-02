"""Overview dashboard page."""

from __future__ import annotations

import dash
from dash import html, dcc
import plotly.graph_objects as go

from tracelens.storage import list_cases
from tracelens.collectors.boot import get_hostname, get_kernel_version, get_distro
from tracelens.collectors.resources import collect_resources
from tracelens.collectors.systemd_units import collect_failed_units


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
        cards.append(_card("Load", f"{resources.load_1:.1f} / {resources.load_5:.1f} / {resources.load_15:.1f}", "#fd7e14"))
        cards.append(_card("Memory", f"{mem_pct:.0f}% used", "#dc3545" if mem_pct > 90 else "#ffc107" if mem_pct > 75 else "#28a745"))

    # Failed services list
    failed_section = []
    if failed:
        failed_section = [
            html.H3("Failed Services", style={"marginTop": "24px"}),
            html.Ul([html.Li(f.name, style={"color": "#dc3545"}) for f in failed]),
        ]

    # Disk usage chart
    disk_chart = html.Div()
    if resources and resources.filesystems:
        fig = go.Figure()
        for fs in resources.filesystems:
            fig.add_trace(go.Bar(
                x=[fs.mountpoint],
                y=[fs.use_percent],
                name=fs.mountpoint,
                marker_color="#dc3545" if fs.use_percent > 90 else "#ffc107" if fs.use_percent > 80 else "#28a745",
            ))
        fig.update_layout(
            title="Filesystem Usage",
            yaxis_title="Usage %",
            yaxis=dict(range=[0, 100]),
            showlegend=False,
            height=300,
            margin=dict(t=40, b=40, l=50, r=20),
        )
        disk_chart = dcc.Graph(figure=fig)

    # Recent cases
    cases_section = []
    if cases:
        cases_section = [
            html.H3("Recent Cases", style={"marginTop": "24px"}),
            html.Table([
                html.Thead(html.Tr([
                    html.Th("Case ID"), html.Th("Created"), html.Th("Findings"), html.Th("Severity"),
                ])),
                html.Tbody([
                    html.Tr([
                        html.Td(c.case_id),
                        html.Td(c.created_at.strftime("%Y-%m-%d %H:%M")),
                        html.Td(str(c.finding_count)),
                        html.Td(c.max_severity, style={"color": _sev_color(c.max_severity)}),
                    ]) for c in cases
                ]),
            ], style={"width": "100%", "borderCollapse": "collapse"}),
        ]

    return html.Div([
        html.H2("System Overview"),
        html.P(distro or "", style={"color": "#6c757d"}),
        html.Div(cards, style={"display": "flex", "gap": "16px", "flexWrap": "wrap"}),
        *failed_section,
        disk_chart,
        *cases_section,
    ])


def _card(title: str, value: str, color: str) -> html.Div:
    return html.Div([
        html.Div(title, style={"fontSize": "12px", "color": "#6c757d", "textTransform": "uppercase"}),
        html.Div(value, style={"fontSize": "20px", "fontWeight": "bold", "color": color}),
    ], style={
        "background": "white",
        "padding": "16px 24px",
        "borderRadius": "8px",
        "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
        "minWidth": "160px",
        "borderTop": f"3px solid {color}",
    })


def _sev_color(sev: str) -> str:
    return {"critical": "#dc3545", "warning": "#ffc107", "info": "#17a2b8", "ok": "#28a745"}.get(sev, "#6c757d")


def register_callbacks(app):
    pass
