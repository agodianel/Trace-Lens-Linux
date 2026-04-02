"""Services dashboard page."""

from __future__ import annotations

from dash import Input, Output, dcc, html

from tracelens.collectors.systemd_units import collect_failed_units, collect_units, get_unit_logs
from tracelens.utils.platform import detect_init_system


def layout():
    manager = detect_init_system()
    return html.Div(
        [
            html.H2("System Services"),
            html.P(f"Detected service manager: {manager}", style={"color": "#6c757d", "marginTop": "-8px"}),
            html.Button(
                "Refresh",
                id="services-refresh",
                n_clicks=0,
                style={"padding": "6px 16px", "cursor": "pointer", "marginBottom": "16px"},
            ),
            dcc.Loading(html.Div(id="services-content")),
        ]
    )


def register_callbacks(app):
    @app.callback(
        Output("services-content", "children"),
        Input("services-refresh", "n_clicks"),
    )
    def update_services(n_clicks):
        try:
            failed = collect_failed_units()
            all_units = collect_units()
        except Exception as e:
            return html.Div(f"Error collecting services: {e}", style={"color": "red"})

        sections = []

        # Failed services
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
                            html.H4(unit.name, style={"color": "#dc3545", "marginBottom": "4px"}),
                            html.P(
                                f"{unit.description}" if unit.description else "",
                                style={"color": "#6c757d", "margin": "0"},
                            ),
                            html.P(f"State: {unit.active_state}/{unit.sub_state}", style={"fontSize": "13px"}),
                            html.Details(
                                [
                                    html.Summary("Recent logs", style={"cursor": "pointer", "fontSize": "13px"}),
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
                        html.H3(f"Failed Services ({len(failed)})", style={"color": "#dc3545"}),
                        *failed_cards,
                    ]
                )
            )

        # Summary of all services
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
                            _stat_card("Failed", str(n_failed), "#dc3545" if n_failed else "#28a745"),
                            _stat_card("Total", str(len(all_units)), "#17a2b8"),
                        ],
                        style={"display": "flex", "gap": "16px", "flexWrap": "wrap", "marginTop": "12px"},
                    ),
                ]
            )
        )

        if not failed:
            sections.append(html.P("No failed services detected.", style={"color": "#28a745", "fontWeight": "bold"}))

        return html.Div(sections)


def _stat_card(label: str, value: str, color: str) -> html.Div:
    return html.Div(
        [
            html.Div(value, style={"fontSize": "28px", "fontWeight": "bold", "color": color}),
            html.Div(label, style={"fontSize": "12px", "color": "#6c757d"}),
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
