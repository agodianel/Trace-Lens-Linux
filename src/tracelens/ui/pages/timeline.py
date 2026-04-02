"""Timeline dashboard page."""

from __future__ import annotations

from datetime import datetime, timedelta

import plotly.graph_objects as go
from dash import Input, Output, State, dcc, html

from tracelens.collectors.journal import collect_journal


def layout():
    return html.Div(
        [
            html.H2("Event Timeline"),
            html.Div(
                [
                    html.Label("Hours back:"),
                    dcc.Input(
                        id="timeline-hours",
                        type="number",
                        value=6,
                        min=1,
                        max=168,
                        style={"width": "80px", "marginLeft": "8px", "marginRight": "16px"},
                    ),
                    html.Label("Unit filter:"),
                    dcc.Input(
                        id="timeline-unit",
                        type="text",
                        placeholder="e.g. docker.service",
                        style={"width": "200px", "marginLeft": "8px", "marginRight": "16px"},
                    ),
                    html.Button(
                        "Refresh", id="timeline-refresh", n_clicks=0, style={"padding": "6px 16px", "cursor": "pointer"}
                    ),
                ],
                style={"marginBottom": "20px", "display": "flex", "alignItems": "center"},
            ),
            dcc.Loading(dcc.Graph(id="timeline-chart")),
        ]
    )


def register_callbacks(app):
    @app.callback(
        Output("timeline-chart", "figure"),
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
            fig.update_layout(title="No events found", height=400)
            return fig

        # Group by priority
        priority_groups = {}
        for ev in events:
            pri = ev.priority.value
            if pri not in priority_groups:
                priority_groups[pri] = {"times": [], "msgs": [], "units": []}
            priority_groups[pri]["times"].append(ev.timestamp)
            priority_groups[pri]["msgs"].append(ev.message[:100])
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
        for pri, data in priority_groups.items():
            fig.add_trace(
                go.Scatter(
                    x=data["times"],
                    y=[pri] * len(data["times"]),
                    mode="markers",
                    name=pri,
                    marker=dict(color=colors.get(pri, "#6c757d"), size=6),
                    text=[f"{u}: {m}" for u, m in zip(data["units"], data["msgs"])],
                    hovertemplate="%{text}<extra>%{x}</extra>",
                )
            )

        fig.update_layout(
            title=f"Events — last {hours}h",
            xaxis_title="Time",
            yaxis_title="Priority",
            yaxis=dict(
                categoryorder="array",
                categoryarray=["debug", "info", "notice", "warning", "err", "crit", "alert", "emerg"],
            ),
            height=450,
            margin=dict(t=40, b=40, l=80, r=20),
            hovermode="closest",
        )
        return fig
