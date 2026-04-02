"""AI Insights dashboard page (optional)."""

from __future__ import annotations

from dash import Input, Output, html

from tracelens.config import get_ai_settings


def layout():
    ai = get_ai_settings()

    if not ai.enabled or ai.provider == "none":
        return html.Div(
            [
                html.H2("AI Insights"),
                html.Div(
                    [
                        html.H3("AI is not configured", style={"color": "#6c757d"}),
                        html.P("TraceLens works fully without AI. This page provides optional AI-powered analysis."),
                        html.P("To enable AI insights run:"),
                        html.Pre(
                            "tracelens ai activate --provider anthropic",
                            style={
                                "background": "#1e1e1e",
                                "color": "#d4d4d4",
                                "padding": "12px",
                                "borderRadius": "6px",
                                "fontSize": "13px",
                            },
                        ),
                        html.P("Then re-run diagnosis to generate AI-powered insights:"),
                        html.Pre(
                            "tracelens diagnose <case_id>",
                            style={
                                "background": "#1e1e1e",
                                "color": "#d4d4d4",
                                "padding": "12px",
                                "borderRadius": "6px",
                                "fontSize": "13px",
                            },
                        ),
                    ],
                    style={
                        "background": "white",
                        "padding": "24px",
                        "borderRadius": "8px",
                        "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                        "maxWidth": "600px",
                    },
                ),
            ]
        )

    return html.Div(
        [
            html.H2("AI Insights"),
            html.Div(
                [
                    html.P(f"Provider: {ai.provider}", style={"color": "#17a2b8", "fontWeight": "bold"}),
                    html.P(
                        "⚠️ AI output is advisory only. Verify findings against evidence.",
                        style={
                            "color": "#6c757d",
                            "fontStyle": "italic",
                            "background": "#fff8e1",
                            "padding": "8px 12px",
                            "borderRadius": "4px",
                        },
                    ),
                ],
                style={"marginBottom": "16px"},
            ),
            html.Div(id="ai-results-container"),
            html.Button(
                "Load AI Results from Latest Case",
                id="ai-load-btn",
                style={
                    "padding": "8px 16px",
                    "cursor": "pointer",
                    "borderRadius": "4px",
                    "border": "1px solid #17a2b8",
                    "background": "#17a2b8",
                    "color": "white",
                },
            ),
        ]
    )


def register_callbacks(app):
    @app.callback(
        Output("ai-results-container", "children"),
        Input("ai-load-btn", "n_clicks"),
        prevent_initial_call=True,
    )
    def load_ai_results(n_clicks):
        import json

        from tracelens.storage import list_cases, resolve_case

        cases = list_cases()
        if not cases:
            return html.P("No cases found. Run 'tracelens capture' first.", style={"color": "#dc3545"})

        latest = cases[-1]
        case_dir = resolve_case(latest.case_id)
        if not case_dir:
            return html.P("Could not resolve latest case.", style={"color": "#dc3545"})

        findings_path = case_dir / "findings.json"
        if not findings_path.exists():
            return html.P(
                f"No diagnosis found for {latest.case_id}. Run 'tracelens diagnose {latest.case_id}' first.",
                style={"color": "#6c757d"},
            )

        try:
            data = json.loads(findings_path.read_text())
        except Exception:
            return html.P("Failed to load findings.", style={"color": "#dc3545"})

        children = [html.H3(f"Case: {latest.case_id}", style={"marginTop": "16px"})]

        ai_summary = data.get("ai_summary")
        ai_root_causes = data.get("ai_root_causes", [])
        ai_next_steps = data.get("ai_next_steps", [])

        if not ai_summary and not ai_root_causes and not ai_next_steps:
            children.append(
                html.P(
                    "No AI insights in this case. Re-run 'tracelens diagnose' with AI enabled.",
                    style={"color": "#6c757d"},
                )
            )
            return html.Div(children)

        if ai_summary:
            children.append(
                html.Div(
                    [
                        html.H4("AI Summary"),
                        html.P(ai_summary, style={"whiteSpace": "pre-wrap", "lineHeight": "1.6"}),
                    ],
                    style={
                        "background": "#f8f9fa",
                        "padding": "16px",
                        "borderRadius": "8px",
                        "marginBottom": "16px",
                        "borderLeft": "4px solid #17a2b8",
                    },
                )
            )

        if ai_root_causes:
            children.append(
                html.Div(
                    [
                        html.H4("Likely Root Causes"),
                        html.Ul([html.Li(cause) for cause in ai_root_causes]),
                    ],
                    style={
                        "background": "#fff3cd",
                        "padding": "16px",
                        "borderRadius": "8px",
                        "marginBottom": "16px",
                        "borderLeft": "4px solid #ffc107",
                    },
                )
            )

        if ai_next_steps:
            children.append(
                html.Div(
                    [
                        html.H4("Suggested Next Steps"),
                        html.Ol([html.Li(step) for step in ai_next_steps]),
                    ],
                    style={
                        "background": "#d4edda",
                        "padding": "16px",
                        "borderRadius": "8px",
                        "marginBottom": "16px",
                        "borderLeft": "4px solid #28a745",
                    },
                )
            )

        return html.Div(children)
