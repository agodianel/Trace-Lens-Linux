"""Kernel / Hardware dashboard page."""

from __future__ import annotations

import plotly.graph_objects as go
from dash import Input, Output, dcc, html

from tracelens.collectors.dmesg import collect_dmesg, detect_hardware_errors, detect_oom_events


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
        try:
            events = collect_dmesg()
        except Exception as e:
            return html.Div(f"Error: {e}", style={"color": "red"})

        if not events:
            return html.P("No kernel messages collected.", style={"color": "#6c757d"})

        oom = detect_oom_events(events)
        hw_errors = detect_hardware_errors(events)
        warnings = [e for e in events if e.level in ("err", "crit", "warning")]

        sections = []

        # Stats
        sections.append(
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

        # OOM events
        if oom:
            sections.append(
                html.Div(
                    [
                        html.H3("OOM Killer Events", style={"color": "#dc3545"}),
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
                    ]
                )
            )

        # Hardware errors
        if hw_errors:
            sections.append(
                html.Div(
                    [
                        html.H3("Hardware Errors", style={"color": "#e74c3c"}),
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
                    ]
                )
            )

        # Level distribution chart
        from collections import Counter

        level_counts = Counter(e.level for e in events)
        if level_counts:
            levels = ["crit", "err", "warning", "info"]
            counts = [level_counts.get(lv, 0) for lv in levels]
            colors = ["#dc3545", "#e74c3c", "#f39c12", "#2ecc71"]

            fig = go.Figure(
                go.Bar(
                    x=levels,
                    y=counts,
                    marker_color=colors,
                )
            )
            fig.update_layout(title="Message Level Distribution", height=300, margin=dict(t=40, b=40, l=50, r=20))
            sections.append(dcc.Graph(figure=fig))

        # Recent warnings/errors
        if warnings:
            sections.append(
                html.Div(
                    [
                        html.H3("Recent Warnings & Errors"),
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

        return html.Div(sections)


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
