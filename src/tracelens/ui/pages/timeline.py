"""Timeline dashboard page — system event timeline visualization."""

from __future__ import annotations

from datetime import datetime, timedelta

import plotly.graph_objects as go
from dash import Input, Output, State, dcc, html

from tracelens.collectors.journal import collect_journal


def layout():
    return html.Div(
        [
            html.H2("Event Timeline"),
            html.P(
                "Visualize system events from the journal over time, "
                "grouped by severity. "
                "Hover over dots to see the service and message. "
                "Use the filters below to narrow results.",
                style={
                    "color": "#6c757d",
                    "marginBottom": "16px",
                    "maxWidth": "700px",
                },
            ),
            html.Div(
                [
                    html.Div(
                        [
                            html.Label(
                                "Hours back:",
                                style={
                                    "fontWeight": "bold",
                                    "fontSize": "13px",
                                },
                            ),
                            dcc.Input(
                                id="timeline-hours",
                                type="number",
                                value=6,
                                min=1,
                                max=168,
                                style={
                                    "width": "80px",
                                    "marginLeft": "8px",
                                    "padding": "6px 10px",
                                    "borderRadius": "4px",
                                    "border": "1px solid #ced4da",
                                },
                            ),
                        ],
                        style={"marginRight": "24px"},
                    ),
                    html.Div(
                        [
                            html.Label(
                                "Unit filter:",
                                style={
                                    "fontWeight": "bold",
                                    "fontSize": "13px",
                                },
                            ),
                            dcc.Input(
                                id="timeline-unit",
                                type="text",
                                placeholder="e.g. docker.service",
                                style={
                                    "width": "200px",
                                    "marginLeft": "8px",
                                    "padding": "6px 10px",
                                    "borderRadius": "4px",
                                    "border": "1px solid #ced4da",
                                },
                            ),
                        ],
                        style={"marginRight": "24px"},
                    ),
                    html.Button(
                        "Refresh",
                        id="timeline-refresh",
                        n_clicks=0,
                        style={
                            "padding": "8px 20px",
                            "cursor": "pointer",
                            "borderRadius": "4px",
                            "border": "1px solid #17a2b8",
                            "background": "#17a2b8",
                            "color": "white",
                            "fontWeight": "bold",
                            "alignSelf": "flex-end",
                        },
                    ),
                ],
                style={
                    "marginBottom": "20px",
                    "display": "flex",
                    "alignItems": "flex-end",
                    "flexWrap": "wrap",
                    "gap": "8px",
                },
            ),
            dcc.Loading(
                html.Div(
                    [
                        dcc.Graph(id="timeline-chart"),
                        html.Div(id="timeline-stats"),
                    ]
                )
            ),
        ]
    )


def register_callbacks(app):
    @app.callback(
        [
            Output("timeline-chart", "figure"),
            Output("timeline-stats", "children"),
        ],
        Input("timeline-refresh", "n_clicks"),
        State("timeline-hours", "value"),
        State("timeline-unit", "value"),
    )
    def update_timeline(n_clicks, hours, unit):
        hours = hours or 6
        since = datetime.now() - timedelta(hours=hours)
        unit = unit.strip() if unit else None

        try:
            events = collect_journal(since=since, unit=unit, max_lines=2000)
        except Exception:
            events = []

        if not events:
            fig = go.Figure()
            fig.update_layout(
                title="No events found for the selected period",
                height=400,
                annotations=[
                    dict(
                        text="Try increasing the time range or removing the unit filter.",
                        xref="paper",
                        yref="paper",
                        x=0.5,
                        y=0.5,
                        showarrow=False,
                        font=dict(size=16, color="#6c757d"),
                    )
                ],
            )
            stats = html.P(
                "No events to display.",
                style={"color": "#6c757d", "marginTop": "12px"},
            )
            return fig, stats

        # Group by priority
        priority_groups = {}
        for ev in events:
            pri = ev.priority.value
            if pri not in priority_groups:
                priority_groups[pri] = {
                    "times": [],
                    "msgs": [],
                    "units": [],
                }
            priority_groups[pri]["times"].append(ev.timestamp)
            priority_groups[pri]["msgs"].append(ev.message[:120])
            priority_groups[pri]["units"].append(ev.unit)

        colors = {
            "emerg": "#7b2d8e",
            "alert": "#8b0000",
            "crit": "#dc3545",
            "err": "#e74c3c",
            "warning": "#f39c12",
            "notice": "#3498db",
            "info": "#2ecc71",
            "debug": "#95a5a6",
        }

        fig = go.Figure()
        ordered = [
            "debug",
            "info",
            "notice",
            "warning",
            "err",
            "crit",
            "alert",
            "emerg",
        ]
        for pri in ordered:
            if pri not in priority_groups:
                continue
            data = priority_groups[pri]
            fig.add_trace(
                go.Scatter(
                    x=data["times"],
                    y=[pri] * len(data["times"]),
                    mode="markers",
                    name=f"{pri} ({len(data['times'])})",
                    marker=dict(color=colors.get(pri, "#6c757d"), size=7),
                    text=[f"{u}: {m}" for u, m in zip(data["units"], data["msgs"])],
                    hovertemplate=("<b>%{text}</b><br>Time: %{x}<extra>%{fullData.name}</extra>"),
                )
            )

        fig.update_layout(
            title=f"System Events — last {hours}h" + (f" (unit: {unit})" if unit else ""),
            xaxis_title="Time",
            yaxis_title="Severity Level",
            yaxis=dict(
                categoryorder="array",
                categoryarray=ordered,
            ),
            height=500,
            margin=dict(t=50, b=50, l=100, r=20),
            hovermode="closest",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.25,
                xanchor="center",
                x=0.5,
            ),
        )

        # Stats summary
        total = len(events)
        err_count = sum(len(d["times"]) for k, d in priority_groups.items() if k in ("err", "crit", "alert", "emerg"))
        warn_count = len(priority_groups.get("warning", {}).get("times", []))

        stats_cards = [
            _mini_card("Total Events", str(total), "#17a2b8"),
            _mini_card(
                "Errors+Critical",
                str(err_count),
                "#dc3545" if err_count else "#28a745",
            ),
            _mini_card(
                "Warnings",
                str(warn_count),
                "#ffc107" if warn_count else "#28a745",
            ),
            _mini_card(
                "Priority Levels",
                str(len(priority_groups)),
                "#6f42c1",
            ),
        ]

        stats = html.Div(
            stats_cards,
            style={
                "display": "flex",
                "gap": "12px",
                "flexWrap": "wrap",
                "marginTop": "16px",
            },
        )

        return fig, stats


def _mini_card(label: str, value: str, color: str) -> html.Div:
    return html.Div(
        [
            html.Div(
                value,
                style={
                    "fontSize": "22px",
                    "fontWeight": "bold",
                    "color": color,
                },
            ),
            html.Div(
                label,
                style={"fontSize": "11px", "color": "#6c757d"},
            ),
        ],
        style={
            "background": "white",
            "padding": "12px 20px",
            "borderRadius": "8px",
            "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
            "textAlign": "center",
            "minWidth": "100px",
            "borderTop": f"3px solid {color}",
        },
    )
