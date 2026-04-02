"""Diff dashboard page."""

from __future__ import annotations

from dash import Input, Output, State, dcc, html

from tracelens.storage import list_cases, load_case_findings, load_case_metadata, resolve_case


def layout():
    cases = list_cases()
    options = [{"label": c.case_id, "value": c.case_id} for c in cases]

    return html.Div(
        [
            html.H2("Case Diff"),
            html.Div(
                [
                    html.Div(
                        [
                            html.Label("Case A:", style={"fontSize": "13px"}),
                            dcc.Dropdown(id="diff-case-a", options=options, style={"width": "300px"}),
                        ],
                        style={"display": "inline-block", "marginRight": "24px"},
                    ),
                    html.Div(
                        [
                            html.Label("Case B:", style={"fontSize": "13px"}),
                            dcc.Dropdown(id="diff-case-b", options=options, style={"width": "300px"}),
                        ],
                        style={"display": "inline-block", "marginRight": "24px"},
                    ),
                    html.Button(
                        "Compare",
                        id="diff-compare",
                        n_clicks=0,
                        style={"padding": "6px 16px", "cursor": "pointer", "verticalAlign": "bottom"},
                    ),
                ],
                style={"marginBottom": "20px", "display": "flex", "alignItems": "flex-end", "gap": "8px"},
            ),
            dcc.Loading(html.Div(id="diff-content")),
        ]
    )


def register_callbacks(app):
    @app.callback(
        Output("diff-content", "children"),
        Input("diff-compare", "n_clicks"),
        State("diff-case-a", "value"),
        State("diff-case-b", "value"),
    )
    def run_diff(n_clicks, case_a, case_b):
        if not case_a or not case_b:
            return html.P("Select two cases to compare.", style={"color": "#6c757d"})

        dir_a = resolve_case(case_a)
        dir_b = resolve_case(case_b)
        if not dir_a or not dir_b:
            return html.P("Case not found.", style={"color": "red"})

        meta_a = load_case_metadata(dir_a)
        meta_b = load_case_metadata(dir_b)
        find_a = load_case_findings(dir_a)
        find_b = load_case_findings(dir_b)

        rows = [
            _diff_row("Hostname", meta_a.hostname, meta_b.hostname),
            _diff_row("Kernel", meta_a.kernel, meta_b.kernel),
            _diff_row("Distro", meta_a.distro, meta_b.distro),
            _diff_row("Created", str(meta_a.created_at), str(meta_b.created_at)),
        ]

        if find_a and find_b:
            rows.append(_diff_row("Severity", find_a.overall_severity.value, find_b.overall_severity.value))
            rows.append(_diff_row("Findings", str(len(find_a.findings)), str(len(find_b.findings))))

            patterns_a = {f.pattern for f in find_a.findings}
            patterns_b = {f.pattern for f in find_b.findings}
            new_p = patterns_b - patterns_a
            resolved_p = patterns_a - patterns_b

            if new_p:
                rows.append(_diff_row("New Issues", "", ", ".join(new_p), highlight="red"))
            if resolved_p:
                rows.append(_diff_row("Resolved", ", ".join(resolved_p), "", highlight="green"))

        table = html.Table(
            [
                html.Thead(
                    html.Tr(
                        [
                            html.Th("Field"),
                            html.Th(case_a),
                            html.Th(case_b),
                        ],
                        style={"background": "#f6f8fa"},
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

        return table


def _diff_row(label: str, val_a: str, val_b: str, highlight: str = "") -> html.Tr:
    style_b = {}
    if highlight == "red":
        style_b = {"color": "#dc3545", "fontWeight": "bold"}
    elif highlight == "green":
        style_b = {"color": "#28a745", "fontWeight": "bold"}
    elif val_a != val_b:
        style_b = {"color": "#fd7e14", "fontWeight": "bold"}

    return html.Tr(
        [
            html.Td(label, style={"fontWeight": "bold", "padding": "8px"}),
            html.Td(val_a, style={"padding": "8px"}),
            html.Td(val_b, style={"padding": "8px", **style_b}),
        ],
        style={"borderBottom": "1px solid #e9ecef"},
    )
