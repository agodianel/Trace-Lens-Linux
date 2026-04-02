"""AI Insights dashboard page — AI-powered analysis viewer."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from dash import Input, Output, State, dcc, html

from tracelens.config import get_ai_settings
from tracelens.storage import list_cases, resolve_case


def _tracelens_bin() -> str:
    """Return the path to the tracelens entry-point script."""
    return str(Path(sys.executable).parent / "tracelens")


def layout():
    ai = get_ai_settings()
    cases = list_cases()

    if not ai.enabled or ai.provider == "none":
        return html.Div(
            [
                html.H2("AI Insights"),
                html.Div(
                    [
                        html.H3("AI is not configured", style={"color": "#6c757d"}),
                        html.P(
                            "TraceLens works fully without AI. "
                            "This page provides optional AI-powered root cause analysis."
                        ),
                        html.Hr(),
                        html.H4("Quick Setup"),
                        html.P("1. Activate AI with your API key:"),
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
                        html.P("2. Run diagnosis on a case to generate AI insights:"),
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
                        html.P("3. Come back here to view the results."),
                        html.Hr(),
                        html.P(
                            "Or use the Command Runner page to run these commands from the dashboard.",
                            style={"color": "#6c757d", "fontSize": "13px"},
                        ),
                        dcc.Link(
                            "Go to Command Runner \u2192",
                            href="/terminal",
                            style={"color": "#17a2b8", "fontWeight": "bold"},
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

    # AI is enabled
    case_options = [
        {
            "label": f"{c.case_id}  ({c.finding_count} findings, {c.max_severity})",
            "value": c.case_id,
        }
        for c in cases
    ]

    return html.Div(
        [
            html.H2("AI Insights"),
            html.Div(
                [
                    html.Div(
                        [
                            html.Span(
                                f"\u2713 Provider: {ai.provider}",
                                style={"color": "#28a745", "fontWeight": "bold", "marginRight": "16px"},
                            ),
                            html.Span(
                                "AI output is advisory only \u2014 verify against evidence.",
                                style={
                                    "color": "#856404",
                                    "background": "#fff8e1",
                                    "padding": "4px 10px",
                                    "borderRadius": "4px",
                                    "fontSize": "13px",
                                },
                            ),
                        ],
                        style={"marginBottom": "16px"},
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Label(
                                        "Select a case:",
                                        style={
                                            "fontWeight": "bold",
                                            "marginBottom": "6px",
                                            "display": "block",
                                        },
                                    ),
                                    dcc.Dropdown(
                                        id="ai-case-select",
                                        options=case_options,
                                        value=cases[0].case_id if cases else None,
                                        placeholder="Choose a case...",
                                    ),
                                ],
                                style={"flex": "1"},
                            ),
                            html.Button(
                                "Re-run Diagnosis with AI",
                                id="ai-rerun-btn",
                                n_clicks=0,
                                style={
                                    "padding": "10px 20px",
                                    "cursor": "pointer",
                                    "borderRadius": "6px",
                                    "border": "none",
                                    "background": "#17a2b8",
                                    "color": "white",
                                    "fontSize": "14px",
                                    "fontWeight": "bold",
                                    "alignSelf": "flex-end",
                                    "whiteSpace": "nowrap",
                                },
                            ),
                        ],
                        style={
                            "display": "flex",
                            "gap": "16px",
                            "alignItems": "flex-end",
                            "flexWrap": "wrap",
                            "marginBottom": "16px",
                        },
                    ),
                ],
                style={
                    "background": "white",
                    "padding": "20px",
                    "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                    "marginBottom": "16px",
                },
            ),
            html.Div(id="ai-rerun-status", style={"marginBottom": "12px"}),
            dcc.Loading(html.Div(id="ai-results-container")),
        ]
    )


def register_callbacks(app):
    @app.callback(
        Output("ai-results-container", "children"),
        Input("ai-case-select", "value"),
        prevent_initial_call=True,
    )
    def load_ai_results(case_id):
        if not case_id:
            return html.P("Select a case to view AI insights.", style={"color": "#6c757d"})

        case_dir = resolve_case(case_id)
        if not case_dir:
            return html.P("Case not found.", style={"color": "#dc3545"})

        findings_path = case_dir / "findings.json"
        if not findings_path.exists():
            return html.Div(
                [
                    html.P(f"No diagnosis found for {case_id}.", style={"color": "#6c757d"}),
                    html.P(
                        'Click "Re-run Diagnosis with AI" above to generate insights.',
                        style={"fontSize": "13px"},
                    ),
                ],
                style={
                    "background": "white",
                    "padding": "20px",
                    "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                },
            )

        try:
            data = json.loads(findings_path.read_text())
        except Exception:
            return html.P("Failed to load findings.", style={"color": "#dc3545"})

        ai_summary = data.get("ai_summary")
        ai_root_causes = data.get("ai_root_causes", [])
        ai_next_steps = data.get("ai_next_steps", [])

        if not ai_summary and not ai_root_causes and not ai_next_steps:
            findings = data.get("findings", [])
            parts = [
                html.P(
                    'No AI insights in this case yet. Click "Re-run Diagnosis with AI" to generate them.',
                    style={"color": "#6c757d", "fontStyle": "italic", "marginBottom": "16px"},
                ),
            ]
            if findings:
                parts.append(html.H4("Current Findings (without AI):"))
                for f in findings[:10]:
                    sev = f.get("severity", "info")
                    sc = _sev_color(sev)
                    parts.append(
                        html.Div(
                            [
                                html.Span(
                                    sev.upper(),
                                    style={
                                        "background": sc,
                                        "color": "white",
                                        "padding": "2px 8px",
                                        "borderRadius": "4px",
                                        "fontSize": "11px",
                                        "fontWeight": "bold",
                                        "marginRight": "8px",
                                    },
                                ),
                                html.Strong(f.get("title", "")),
                                html.P(
                                    f.get("summary", ""),
                                    style={"margin": "4px 0 0 0", "color": "#6c757d", "fontSize": "13px"},
                                ),
                            ],
                            style={
                                "padding": "10px",
                                "borderLeft": f"3px solid {sc}",
                                "marginBottom": "8px",
                                "background": "#fff",
                                "borderRadius": "4px",
                            },
                        )
                    )
            return html.Div(
                parts,
                style={"background": "#f8f9fa", "padding": "20px", "borderRadius": "8px"},
            )

        # Has AI insights
        children = [html.H3(f"AI Analysis \u2014 {case_id}", style={"marginBottom": "16px"})]

        if ai_summary:
            children.append(
                html.Div(
                    [
                        html.H4("AI Summary", style={"marginBottom": "8px"}),
                        html.P(
                            ai_summary,
                            style={"whiteSpace": "pre-wrap", "lineHeight": "1.7", "fontSize": "14px"},
                        ),
                    ],
                    style={
                        "background": "white",
                        "padding": "20px",
                        "borderRadius": "8px",
                        "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                        "borderLeft": "4px solid #17a2b8",
                        "marginBottom": "16px",
                    },
                )
            )

        if ai_root_causes:
            children.append(
                html.Div(
                    [
                        html.H4("Likely Root Causes", style={"marginBottom": "8px"}),
                        html.Ul(
                            [
                                html.Li(cause, style={"marginBottom": "6px", "lineHeight": "1.5"})
                                for cause in ai_root_causes
                            ]
                        ),
                    ],
                    style={
                        "background": "#fff3cd",
                        "padding": "20px",
                        "borderRadius": "8px",
                        "borderLeft": "4px solid #ffc107",
                        "marginBottom": "16px",
                    },
                )
            )

        if ai_next_steps:
            children.append(
                html.Div(
                    [
                        html.H4("Suggested Next Steps", style={"marginBottom": "8px"}),
                        html.Ol(
                            [
                                html.Li(step, style={"marginBottom": "6px", "lineHeight": "1.5"})
                                for step in ai_next_steps
                            ]
                        ),
                    ],
                    style={
                        "background": "#d4edda",
                        "padding": "20px",
                        "borderRadius": "8px",
                        "borderLeft": "4px solid #28a745",
                        "marginBottom": "16px",
                    },
                )
            )

        return html.Div(children)

    @app.callback(
        Output("ai-rerun-status", "children"),
        Input("ai-rerun-btn", "n_clicks"),
        State("ai-case-select", "value"),
        prevent_initial_call=True,
    )
    def rerun_diagnosis(n_clicks, case_id):
        if not case_id:
            return html.Span("Select a case first.", style={"color": "#dc3545"})

        try:
            result = subprocess.run(
                [_tracelens_bin(), "diagnose", case_id],
                capture_output=True,
                text=True,
                timeout=120,
            )
            output = result.stdout + result.stderr
            output = re.sub(r"\x1b\[[0-9;]*m", "", output)
            success = result.returncode == 0
            icon = "\u2713" if success else "\u2717"
            color = "#28a745" if success else "#dc3545"
            parts = [
                html.Span(
                    f"{icon} tracelens diagnose {case_id}",
                    style={"color": color, "fontWeight": "bold", "fontFamily": "monospace"},
                ),
            ]
            if success:
                parts.append(
                    html.P(
                        "Re-select the case above to see updated AI insights.",
                        style={"fontSize": "13px", "color": "#6c757d"},
                    )
                )
            if output.strip():
                parts.append(
                    html.Details(
                        [
                            html.Summary("Output", style={"cursor": "pointer", "fontSize": "13px"}),
                            html.Pre(
                                output[-2000:],
                                style={
                                    "background": "#1e1e1e",
                                    "color": "#d4d4d4",
                                    "padding": "12px",
                                    "borderRadius": "6px",
                                    "fontSize": "12px",
                                    "maxHeight": "200px",
                                    "overflow": "auto",
                                },
                            ),
                        ]
                    )
                )
            return html.Div(parts)
        except subprocess.TimeoutExpired:
            return html.Span("Command timed out (120s limit).", style={"color": "#dc3545"})
        except Exception as e:
            return html.Span(f"Error: {e}", style={"color": "#dc3545"})


def _sev_color(sev: str) -> str:
    return {
        "critical": "#dc3545",
        "warning": "#ffc107",
        "info": "#17a2b8",
        "ok": "#28a745",
    }.get(sev, "#6c757d")
