"""Reports dashboard page."""

from __future__ import annotations

import dash
from dash import html, dcc, Input, Output
from pathlib import Path

from tracelens.storage import list_cases


def layout():
    cases = list_cases()

    if not cases:
        return html.Div([
            html.H2("Reports"),
            html.P("No cases found. Run 'tracelens capture' and 'tracelens report' to generate reports.",
                    style={"color": "#6c757d"}),
        ])

    case_cards = []
    for c in cases:
        case_dir = Path(c.path)
        report_files = list(case_dir.glob("report.*"))

        reports = []
        for rf in report_files:
            reports.append(html.Span(rf.suffix.lstrip("."), style={
                "background": "#e9ecef", "padding": "2px 8px", "borderRadius": "12px",
                "fontSize": "12px", "marginRight": "6px",
            }))

        case_cards.append(html.Div([
            html.Div([
                html.Strong(c.case_id),
                html.Span(f"  {c.created_at.strftime('%Y-%m-%d %H:%M')}", style={"color": "#6c757d", "marginLeft": "12px"}),
            ]),
            html.Div([
                html.Span(f"{c.finding_count} findings", style={"marginRight": "12px", "fontSize": "13px"}),
                html.Span(c.max_severity, style={"color": _sev_color(c.max_severity), "fontWeight": "bold", "fontSize": "13px"}),
            ], style={"marginTop": "4px"}),
            html.Div(reports, style={"marginTop": "6px"}) if reports else html.Div(),
        ], style={
            "background": "white", "padding": "16px", "borderRadius": "6px",
            "marginBottom": "10px", "boxShadow": "0 1px 3px rgba(0,0,0,0.08)",
            "borderLeft": f"4px solid {_sev_color(c.max_severity)}",
        }))

    return html.Div([
        html.H2("Reports"),
        html.P("Generate reports with: tracelens report <case-id> --format md|html|json|text",
               style={"color": "#6c757d", "fontSize": "13px", "marginBottom": "16px"}),
        *case_cards,
    ])


def _sev_color(sev: str) -> str:
    return {"critical": "#dc3545", "warning": "#ffc107", "info": "#17a2b8", "ok": "#28a745"}.get(sev, "#6c757d")


def register_callbacks(app):
    pass
