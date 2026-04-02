"""Logs explorer dashboard page."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

import plotly.graph_objects as go
from dash import Input, Output, State, dcc, html

from tracelens.collectors.journal import collect_journal
from tracelens.schemas.events import Priority

_PRIORITY_RANK = {
    Priority.EMERG: 0,
    Priority.ALERT: 1,
    Priority.CRIT: 2,
    Priority.ERR: 3,
    Priority.WARNING: 4,
    Priority.NOTICE: 5,
    Priority.INFO: 6,
    Priority.DEBUG: 7,
}

_PRI_COLORS = {
    "emerg": "#7b2d8e",
    "alert": "#8b0000",
    "crit": "#dc3545",
    "err": "#e74c3c",
    "warning": "#f39c12",
    "notice": "#3498db",
    "info": "#2ecc71",
    "debug": "#95a5a6",
}


def layout():
    return html.Div(
        [
            html.H2("Log Explorer"),
            html.Div(
                [
                    html.Div(
                        [
                            html.Label("Hours back:", style={"fontSize": "13px"}),
                            dcc.Input(
                                id="logs-hours",
                                type="number",
                                value=1,
                                min=1,
                                max=168,
                                debounce=True,
                                style={"width": "70px", "marginLeft": "6px"},
                            ),
                        ],
                        style={"display": "inline-block", "marginRight": "16px"},
                    ),
                    html.Div(
                        [
                            html.Label("Min severity:", style={"fontSize": "13px"}),
                            dcc.Dropdown(
                                id="logs-priority",
                                options=[
                                    {"label": "All", "value": "all"},
                                    {"label": "\u26d4 Emergency", "value": "emerg"},
                                    {"label": "\u26d4 Alert", "value": "alert"},
                                    {"label": "\u26a0 Critical", "value": "crit"},
                                    {"label": "\u26a0 Error", "value": "err"},
                                    {"label": "\u26a0 Warning", "value": "warning"},
                                    {"label": "\u2139 Notice", "value": "notice"},
                                    {"label": "\u2139 Info", "value": "info"},
                                    {"label": "\u2139 Debug", "value": "debug"},
                                ],
                                value="all",
                                clearable=False,
                                style={"width": "170px", "display": "inline-block", "marginLeft": "6px"},
                            ),
                        ],
                        style={"display": "inline-block", "marginRight": "16px"},
                    ),
                    html.Div(
                        [
                            html.Label("Exact priority:", style={"fontSize": "13px"}),
                            dcc.Dropdown(
                                id="logs-exact-priority",
                                options=[
                                    {"label": "Any", "value": "any"},
                                    {"label": "Emergency", "value": "emerg"},
                                    {"label": "Alert", "value": "alert"},
                                    {"label": "Critical", "value": "crit"},
                                    {"label": "Error", "value": "err"},
                                    {"label": "Warning", "value": "warning"},
                                    {"label": "Notice", "value": "notice"},
                                    {"label": "Info", "value": "info"},
                                    {"label": "Debug", "value": "debug"},
                                ],
                                value="any",
                                clearable=False,
                                style={"width": "150px", "display": "inline-block", "marginLeft": "6px"},
                            ),
                        ],
                        style={"display": "inline-block", "marginRight": "16px"},
                    ),
                    html.Div(
                        [
                            html.Label("Unit:", style={"fontSize": "13px"}),
                            dcc.Input(
                                id="logs-unit",
                                type="text",
                                placeholder="e.g. sshd.service",
                                debounce=True,
                                style={"width": "180px", "marginLeft": "6px"},
                            ),
                        ],
                        style={"display": "inline-block", "marginRight": "16px"},
                    ),
                    html.Div(
                        [
                            html.Label("Search:", style={"fontSize": "13px"}),
                            dcc.Input(
                                id="logs-search",
                                type="text",
                                placeholder="keyword",
                                debounce=True,
                                style={"width": "150px", "marginLeft": "6px"},
                            ),
                        ],
                        style={"display": "inline-block", "marginRight": "16px"},
                    ),
                    html.Button(
                        "Refresh",
                        id="logs-refresh",
                        n_clicks=0,
                        style={"padding": "6px 16px", "cursor": "pointer", "verticalAlign": "bottom"},
                    ),
                ],
                style={
                    "marginBottom": "16px",
                    "display": "flex",
                    "alignItems": "flex-end",
                    "flexWrap": "wrap",
                    "gap": "8px",
                },
            ),
            html.Div(id="logs-count", style={"color": "#6c757d", "marginBottom": "8px", "fontSize": "13px"}),
            html.Div(id="logs-stats", style={"marginBottom": "12px"}),
            dcc.Loading(html.Div(id="logs-content")),
        ]
    )


def register_callbacks(app):
    @app.callback(
        [
            Output("logs-content", "children"),
            Output("logs-count", "children"),
            Output("logs-stats", "children"),
        ],
        [
            Input("logs-refresh", "n_clicks"),
            Input("logs-priority", "value"),
            Input("logs-exact-priority", "value"),
            Input("logs-hours", "value"),
            Input("logs-unit", "value"),
            Input("logs-search", "value"),
        ],
    )
    def update_logs(n_clicks, priority, exact_priority, hours, unit, search):
        hours = hours or 1
        since = datetime.now() - timedelta(hours=hours)
        unit = unit.strip() if unit else None
        jctl_priority = priority if priority and priority != "all" else None
        search = search.strip().lower() if search else None

        try:
            events = collect_journal(since=since, unit=unit, priority=jctl_priority, max_lines=2000)
        except Exception as e:
            return html.Div(f"Error: {e}", style={"color": "red"}), "", ""

        # Apply exact-priority client-side filter
        if exact_priority and exact_priority != "any":
            try:
                target = Priority(exact_priority)
                events = [e for e in events if e.priority == target]
            except ValueError:
                pass

        if search:
            events = [e for e in events if search in e.message.lower()]

        # Priority distribution stats
        pri_counts = Counter(e.priority.value for e in events)
        stats_children = _build_stats(pri_counts, len(events))

        if not events:
            return (
                html.P("No log entries found.", style={"color": "#6c757d"}),
                "0 entries",
                stats_children,
            )

        rows = []
        for ev in events[-500:]:
            color = _PRI_COLORS.get(ev.priority.value, "#333")
            rows.append(
                html.Tr(
                    [
                        html.Td(
                            ev.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                            style={"fontSize": "12px", "color": "#6c757d", "whiteSpace": "nowrap"},
                        ),
                        html.Td(
                            ev.priority.value,
                            style={
                                "color": color,
                                "fontWeight": "bold",
                                "fontSize": "12px",
                                "whiteSpace": "nowrap",
                            },
                        ),
                        html.Td(
                            ev.unit[:40] if ev.unit else "",
                            style={"fontSize": "12px", "color": "#17a2b8", "whiteSpace": "nowrap"},
                        ),
                        html.Td(
                            ev.syslog_identifier or "",
                            style={"fontSize": "12px", "color": "#6c757d", "whiteSpace": "nowrap"},
                        ),
                        html.Td(
                            ev.message[:300],
                            style={"fontSize": "12px", "wordBreak": "break-word"},
                        ),
                    ],
                    style={"borderBottom": "1px solid #e9ecef"},
                )
            )

        table = html.Table(
            [
                html.Thead(
                    html.Tr(
                        [
                            html.Th("Timestamp", style={"whiteSpace": "nowrap"}),
                            html.Th("Priority"),
                            html.Th("Unit"),
                            html.Th("Ident"),
                            html.Th("Message"),
                        ],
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
        )

        return (
            table,
            f"{len(events)} entries (showing last {min(500, len(events))})",
            stats_children,
        )


def _build_stats(pri_counts: Counter, total: int) -> html.Div:
    if not total:
        return ""

    badges = []
    for pri in ["emerg", "alert", "crit", "err", "warning", "notice", "info", "debug"]:
        count = pri_counts.get(pri, 0)
        if count:
            badges.append(
                html.Span(
                    f"{pri} {count}",
                    style={
                        "background": _PRI_COLORS.get(pri, "#333"),
                        "color": "white",
                        "padding": "2px 8px",
                        "borderRadius": "10px",
                        "fontSize": "11px",
                        "fontWeight": "bold",
                        "marginRight": "6px",
                    },
                )
            )

    return html.Div(badges, style={"marginBottom": "8px"})
