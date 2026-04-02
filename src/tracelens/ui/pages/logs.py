"""Logs explorer dashboard page."""

from __future__ import annotations

from datetime import datetime, timedelta

from dash import Input, Output, State, dcc, html

from tracelens.collectors.journal import collect_journal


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
                                style={"width": "70px", "marginLeft": "6px"},
                            ),
                        ],
                        style={"display": "inline-block", "marginRight": "16px"},
                    ),
                    html.Div(
                        [
                            html.Label("Priority:", style={"fontSize": "13px"}),
                            dcc.Dropdown(
                                id="logs-priority",
                                options=[
                                    {"label": "All", "value": ""},
                                    {"label": "Emergency", "value": "emerg"},
                                    {"label": "Alert", "value": "alert"},
                                    {"label": "Critical", "value": "crit"},
                                    {"label": "Error", "value": "err"},
                                    {"label": "Warning", "value": "warning"},
                                    {"label": "Notice", "value": "notice"},
                                    {"label": "Info", "value": "info"},
                                ],
                                value="",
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
                                style={"width": "150px", "marginLeft": "6px"},
                            ),
                        ],
                        style={"display": "inline-block", "marginRight": "16px"},
                    ),
                    html.Button(
                        "Search",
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
            dcc.Loading(html.Div(id="logs-content")),
        ]
    )


def register_callbacks(app):
    @app.callback(
        [Output("logs-content", "children"), Output("logs-count", "children")],
        Input("logs-refresh", "n_clicks"),
        State("logs-hours", "value"),
        State("logs-priority", "value"),
        State("logs-unit", "value"),
        State("logs-search", "value"),
    )
    def update_logs(n_clicks, hours, priority, unit, search):
        hours = hours or 1
        since = datetime.now() - timedelta(hours=hours)
        unit = unit.strip() if unit else None
        priority = priority if priority else None
        search = search.strip().lower() if search else None

        try:
            events = collect_journal(since=since, unit=unit, priority=priority, max_lines=1000)
        except Exception as e:
            return html.Div(f"Error: {e}", style={"color": "red"}), ""

        if search:
            events = [e for e in events if search in e.message.lower()]

        if not events:
            return html.P("No log entries found.", style={"color": "#6c757d"}), "0 entries"

        pri_colors = {
            "emerg": "#7b2d8e",
            "alert": "#8b0000",
            "crit": "#dc3545",
            "err": "#e74c3c",
            "warning": "#f39c12",
            "notice": "#3498db",
            "info": "#2ecc71",
            "debug": "#95a5a6",
        }

        rows = []
        for ev in events[-500:]:  # Show last 500
            color = pri_colors.get(ev.priority.value, "#333")
            rows.append(
                html.Tr(
                    [
                        html.Td(
                            ev.timestamp.strftime("%H:%M:%S"),
                            style={"fontSize": "12px", "color": "#6c757d", "whiteSpace": "nowrap"},
                        ),
                        html.Td(
                            ev.priority.value[:4], style={"color": color, "fontWeight": "bold", "fontSize": "12px"}
                        ),
                        html.Td(ev.unit[:30] if ev.unit else "", style={"fontSize": "12px", "color": "#17a2b8"}),
                        html.Td(ev.message[:200], style={"fontSize": "12px", "wordBreak": "break-word"}),
                    ],
                    style={"borderBottom": "1px solid #e9ecef"},
                )
            )

        table = html.Table(
            [
                html.Thead(
                    html.Tr(
                        [
                            html.Th("Time"),
                            html.Th("Pri"),
                            html.Th("Unit"),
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

        return table, f"{len(events)} entries (showing last {min(500, len(events))})"
