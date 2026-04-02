"""Services dashboard page — interactive service browser."""

from __future__ import annotations

import dash
from dash import Input, Output, State, dcc, html, no_update

from tracelens.collectors.systemd_units import (
    collect_failed_units,
    collect_units,
    get_unit_logs,
)
from tracelens.utils.platform import detect_init_system


def layout():
    manager = detect_init_system()
    return html.Div(
        [
            html.H2("System Services"),
            html.P(
                f"Detected service manager: {manager}",
                style={"color": "#6c757d", "marginTop": "-8px"},
            ),
            html.Div(
                [
                    html.Label("Filter:", style={"marginRight": "8px"}),
                    dcc.Input(
                        id="services-filter",
                        type="text",
                        placeholder="Type to search services…",
                        debounce=True,
                        style={
                            "width": "260px",
                            "padding": "6px 10px",
                            "borderRadius": "4px",
                            "border": "1px solid #ced4da",
                            "marginRight": "16px",
                        },
                    ),
                    dcc.Dropdown(
                        id="services-state-filter",
                        options=[
                            {"label": "All", "value": "all"},
                            {"label": "Active", "value": "active"},
                            {"label": "Failed", "value": "failed"},
                            {"label": "Inactive", "value": "inactive"},
                        ],
                        value="all",
                        clearable=False,
                        style={"width": "160px", "display": "inline-block"},
                    ),
                    html.Button(
                        "Refresh",
                        id="services-refresh",
                        n_clicks=0,
                        style={
                            "padding": "6px 16px",
                            "cursor": "pointer",
                            "marginLeft": "16px",
                            "borderRadius": "4px",
                            "border": "1px solid #17a2b8",
                            "background": "#17a2b8",
                            "color": "white",
                            "fontWeight": "bold",
                        },
                    ),
                ],
                style={
                    "marginBottom": "20px",
                    "display": "flex",
                    "alignItems": "center",
                    "flexWrap": "wrap",
                    "gap": "4px",
                },
            ),
            dcc.Loading(html.Div(id="services-content")),
            # Hidden store for selected service
            dcc.Store(id="services-selected", data=None),
            html.Div(id="services-detail", style={"marginTop": "16px"}),
        ]
    )


def register_callbacks(app):
    @app.callback(
        Output("services-content", "children"),
        Input("services-refresh", "n_clicks"),
        State("services-filter", "value"),
        State("services-state-filter", "value"),
    )
    def update_services(n_clicks, name_filter, state_filter):
        try:
            failed = collect_failed_units()
            all_units = collect_units()
        except Exception as e:
            return html.Div(
                f"Error collecting services: {e}",
                style={"color": "red"},
            )

        sections = []

        # Summary cards
        active = sum(1 for u in all_units if u.active_state == "active")
        inactive = sum(1 for u in all_units if u.active_state == "inactive")
        n_failed = sum(1 for u in all_units if u.active_state == "failed")

        sections.append(
            html.Div(
                [
                    html.H3("Service Summary"),
                    html.Div(
                        [
                            _stat_card("Active", str(active), "#28a745"),
                            _stat_card("Inactive", str(inactive), "#6c757d"),
                            _stat_card(
                                "Failed",
                                str(n_failed),
                                "#dc3545" if n_failed else "#28a745",
                            ),
                            _stat_card("Total", str(len(all_units)), "#17a2b8"),
                        ],
                        style={
                            "display": "flex",
                            "gap": "16px",
                            "flexWrap": "wrap",
                            "marginTop": "12px",
                        },
                    ),
                ]
            )
        )

        # Failed services (always shown at top)
        if failed:
            failed_cards = []
            for unit in failed:
                logs = []
                try:
                    logs = get_unit_logs(unit.name, lines=10)
                except Exception:
                    pass

                failed_cards.append(
                    html.Div(
                        [
                            html.H4(
                                unit.name,
                                style={
                                    "color": "#dc3545",
                                    "marginBottom": "4px",
                                },
                            ),
                            html.P(
                                unit.description or "",
                                style={"color": "#6c757d", "margin": "0"},
                            ),
                            html.P(
                                f"State: {unit.active_state}/{unit.sub_state}",
                                style={"fontSize": "13px"},
                            ),
                            html.Details(
                                [
                                    html.Summary(
                                        "Recent logs",
                                        style={
                                            "cursor": "pointer",
                                            "fontSize": "13px",
                                        },
                                    ),
                                    html.Pre(
                                        "\n".join(logs[-10:]) if logs else "No logs available",
                                        style={
                                            "fontSize": "11px",
                                            "background": "#1e1e1e",
                                            "color": "#d4d4d4",
                                            "padding": "8px",
                                            "borderRadius": "4px",
                                            "overflow": "auto",
                                            "maxHeight": "200px",
                                        },
                                    ),
                                ]
                            ),
                        ],
                        style={
                            "background": "white",
                            "padding": "16px",
                            "borderRadius": "6px",
                            "borderLeft": "4px solid #dc3545",
                            "marginBottom": "12px",
                            "boxShadow": "0 1px 3px rgba(0,0,0,0.08)",
                        },
                    )
                )
            sections.append(
                html.Div(
                    [
                        html.H3(
                            f"Failed Services ({len(failed)})",
                            style={"color": "#dc3545"},
                        ),
                        *failed_cards,
                    ]
                )
            )

        # --- Clickable service list ---
        filtered = list(all_units)

        # Apply name filter
        if name_filter:
            q = name_filter.lower()
            filtered = [u for u in filtered if q in u.name.lower() or q in (u.description or "").lower()]

        # Apply state filter
        if state_filter and state_filter != "all":
            filtered = [u for u in filtered if u.active_state == state_filter]

        # Sort: failed first, then active, then inactive
        state_order = {"failed": 0, "active": 1, "inactive": 2}
        filtered.sort(
            key=lambda u: (
                state_order.get(u.active_state, 3),
                u.name,
            )
        )

        service_rows = []
        for u in filtered[:200]:  # Cap at 200 for performance
            sc = _state_color(u.active_state)
            service_rows.append(
                html.Div(
                    [
                        html.Div(
                            [
                                html.Span(
                                    "● ",
                                    style={
                                        "color": sc,
                                        "fontSize": "16px",
                                    },
                                ),
                                html.Strong(
                                    u.name,
                                    style={"fontSize": "14px"},
                                ),
                                html.Span(
                                    f"  {u.active_state}/{u.sub_state}",
                                    style={
                                        "color": sc,
                                        "fontSize": "12px",
                                        "marginLeft": "8px",
                                    },
                                ),
                            ]
                        ),
                        html.Div(
                            u.description or "",
                            style={
                                "color": "#6c757d",
                                "fontSize": "12px",
                                "marginLeft": "22px",
                            },
                        ),
                    ],
                    id={"type": "svc-row", "index": u.name},
                    n_clicks=0,
                    style={
                        "padding": "8px 12px",
                        "borderBottom": "1px solid #e9ecef",
                        "cursor": "pointer",
                        "transition": "background 0.15s",
                    },
                )
            )

        showing = len(filtered)
        total = len(all_units)
        sections.append(
            html.Div(
                [
                    html.H3(
                        [
                            "All Services ",
                            html.Span(
                                f"({showing}{' of ' + str(total) if showing < total else ''})",
                                style={
                                    "fontSize": "14px",
                                    "color": "#6c757d",
                                    "fontWeight": "normal",
                                },
                            ),
                        ]
                    ),
                    html.P(
                        "Click a service to view its recent logs.",
                        style={
                            "color": "#6c757d",
                            "fontSize": "13px",
                            "marginBottom": "12px",
                        },
                    ),
                    html.Div(
                        service_rows
                        if service_rows
                        else [
                            html.P(
                                "No services match the filter.",
                                style={"color": "#6c757d"},
                            )
                        ],
                        style={
                            "background": "white",
                            "borderRadius": "8px",
                            "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                            "maxHeight": "500px",
                            "overflow": "auto",
                        },
                    ),
                ],
                style={"marginTop": "24px"},
            )
        )

        return html.Div(sections)

    @app.callback(
        Output("services-detail", "children"),
        Input({"type": "svc-row", "index": dash.ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def show_service_detail(n_clicks_list):
        from dash import ctx

        if not ctx.triggered_id:
            return no_update

        svc_name = ctx.triggered_id["index"]

        # Fetch logs for this service
        logs = []
        try:
            logs = get_unit_logs(svc_name, lines=50)
        except Exception:
            pass

        # Fetch unit info
        try:
            all_units = collect_units()
            unit = next((u for u in all_units if u.name == svc_name), None)
        except Exception:
            unit = None

        parts = [
            html.H3(
                [
                    html.Span(
                        "● ",
                        style={"color": _state_color(unit.active_state if unit else "")},
                    ),
                    svc_name,
                ],
                style={"marginBottom": "8px"},
            ),
        ]

        if unit:
            parts.append(
                html.Div(
                    [
                        _info_pill("State", unit.active_state, _state_color(unit.active_state)),
                        _info_pill("Sub", unit.sub_state, "#6c757d"),
                        _info_pill("Load", unit.load_state, "#17a2b8"),
                    ],
                    style={
                        "display": "flex",
                        "gap": "8px",
                        "marginBottom": "12px",
                        "flexWrap": "wrap",
                    },
                )
            )
            if unit.description:
                parts.append(
                    html.P(
                        unit.description,
                        style={
                            "color": "#6c757d",
                            "marginBottom": "12px",
                        },
                    )
                )

        parts.append(html.H4("Recent Logs"))
        if logs:
            parts.append(
                html.Pre(
                    "\n".join(logs[-50:]),
                    style={
                        "background": "#1e1e1e",
                        "color": "#d4d4d4",
                        "padding": "16px",
                        "borderRadius": "6px",
                        "overflow": "auto",
                        "maxHeight": "400px",
                        "fontSize": "12px",
                        "lineHeight": "1.5",
                        "whiteSpace": "pre-wrap",
                    },
                )
            )
        else:
            parts.append(
                html.P(
                    "No logs available for this service.",
                    style={"color": "#6c757d"},
                )
            )

        return html.Div(
            parts,
            style={
                "background": "white",
                "padding": "20px",
                "borderRadius": "8px",
                "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
            },
        )


def _stat_card(label: str, value: str, color: str) -> html.Div:
    return html.Div(
        [
            html.Div(
                value,
                style={
                    "fontSize": "28px",
                    "fontWeight": "bold",
                    "color": color,
                },
            ),
            html.Div(
                label,
                style={"fontSize": "12px", "color": "#6c757d"},
            ),
        ],
        style={
            "background": "white",
            "padding": "16px 24px",
            "borderRadius": "8px",
            "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
            "textAlign": "center",
            "minWidth": "100px",
        },
    )


def _state_color(state: str) -> str:
    return {
        "active": "#28a745",
        "failed": "#dc3545",
        "inactive": "#6c757d",
        "activating": "#ffc107",
        "deactivating": "#ffc107",
    }.get(state, "#6c757d")


def _info_pill(label: str, value: str, color: str) -> html.Span:
    return html.Span(
        f"{label}: {value}",
        style={
            "background": "#f8f9fa",
            "border": f"1px solid {color}",
            "color": color,
            "padding": "2px 10px",
            "borderRadius": "16px",
            "fontSize": "12px",
            "fontWeight": "bold",
        },
    )
