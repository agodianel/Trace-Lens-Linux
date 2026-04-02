"""AI Insights dashboard page — AI-powered analysis with API key configuration."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from dash import Input, Output, State, dcc, html, no_update

from tracelens.config import get_ai_settings, save_ai_settings
from tracelens.storage import list_cases, resolve_case


def _tracelens_bin() -> str:
    """Return the path to the tracelens entry-point script."""
    return str(Path(sys.executable).parent / "tracelens")


def layout():
    ai = get_ai_settings()
    cases = list_cases()
    case_options = [
        {
            "label": f"{c.case_id}  ({c.finding_count} findings, {c.max_severity})",
            "value": c.case_id,
        }
        for c in cases
    ]

    # Mask key for display
    masked_key = ""
    if ai.api_key:
        masked_key = ai.api_key[:8] + "\u2022" * 20 + ai.api_key[-4:] if len(ai.api_key) > 12 else "\u2022" * 10

    return html.Div(
        [
            html.H2("AI Insights"),
            # ── AI Configuration Panel ──
            html.Div(
                [
                    html.H4("\u2699 AI Configuration", style={"marginBottom": "12px"}),
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Label(
                                        "Provider:",
                                        style={"fontWeight": "bold", "fontSize": "13px", "marginBottom": "4px"},
                                    ),
                                    dcc.Dropdown(
                                        id="ai-provider-select",
                                        options=[
                                            {"label": "Disabled", "value": "none"},
                                            {"label": "Anthropic (Claude)", "value": "anthropic"},
                                        ],
                                        value=ai.provider if ai.enabled else "none",
                                        clearable=False,
                                        style={"width": "200px"},
                                    ),
                                ],
                                style={"marginRight": "16px"},
                            ),
                            html.Div(
                                [
                                    html.Label(
                                        "API Key:",
                                        style={"fontWeight": "bold", "fontSize": "13px", "marginBottom": "4px"},
                                    ),
                                    dcc.Input(
                                        id="ai-api-key-input",
                                        type="password",
                                        placeholder="sk-ant-... or paste your API key",
                                        value="",
                                        style={"width": "350px"},
                                    ),
                                    html.Span(
                                        f"  Current: {masked_key}" if masked_key else "  No key set",
                                        id="ai-key-status",
                                        style={
                                            "fontSize": "12px",
                                            "color": "#28a745" if masked_key else "#dc3545",
                                            "marginLeft": "8px",
                                        },
                                    ),
                                ],
                                style={"marginRight": "16px", "flex": "1"},
                            ),
                            html.Button(
                                "Save Settings",
                                id="ai-save-settings",
                                n_clicks=0,
                                style={
                                    "padding": "8px 20px",
                                    "cursor": "pointer",
                                    "borderRadius": "6px",
                                    "border": "none",
                                    "background": "#28a745",
                                    "color": "white",
                                    "fontWeight": "bold",
                                    "alignSelf": "flex-end",
                                },
                            ),
                        ],
                        style={
                            "display": "flex",
                            "alignItems": "flex-end",
                            "flexWrap": "wrap",
                            "gap": "8px",
                        },
                    ),
                    html.Div(id="ai-settings-status", style={"marginTop": "8px"}),
                    html.P(
                        "Your API key is stored locally in ~/.local/share/tracelens/config/settings.toml. "
                        "It is never sent anywhere except the AI provider\u2019s API.",
                        style={"fontSize": "12px", "color": "#6c757d", "marginTop": "8px"},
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
            # ── Analysis Panel ──
            html.Div(
                [
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Label(
                                        "Select case:",
                                        style={"fontWeight": "bold", "marginBottom": "6px", "display": "block"},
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
                                "Run AI Diagnosis",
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
    # ── Save AI settings ──
    @app.callback(
        Output("ai-settings-status", "children"),
        Input("ai-save-settings", "n_clicks"),
        State("ai-provider-select", "value"),
        State("ai-api-key-input", "value"),
        prevent_initial_call=True,
    )
    def save_settings(n_clicks, provider, api_key):
        if not provider:
            return html.Span("Select a provider.", style={"color": "#dc3545"})

        enabled = provider != "none"
        api_key = api_key.strip() if api_key else ""

        # If no new key typed, keep existing
        if not api_key:
            existing = get_ai_settings()
            api_key = existing.api_key

        try:
            path = save_ai_settings(enabled=enabled, provider=provider, api_key=api_key)
            parts = [
                html.Span(
                    "\u2713 Settings saved. ",
                    style={"color": "#28a745", "fontWeight": "bold"},
                ),
                html.Span(
                    f"Provider: {provider}, Key: {'set' if api_key else 'not set'}. ",
                    style={"fontSize": "13px"},
                ),
            ]
            if enabled and api_key:
                avail = _check_provider(provider)
                if avail:
                    parts.append(
                        html.Span(
                            "\u2713 Provider connection OK",
                            style={"color": "#28a745", "fontSize": "13px"},
                        )
                    )
                else:
                    parts.append(
                        html.Span(
                            "\u26a0 Provider not available (check key or install anthropic package)",
                            style={"color": "#fd7e14", "fontSize": "13px"},
                        )
                    )
            return html.Div(parts)
        except Exception as e:
            return html.Span(f"Error saving: {e}", style={"color": "#dc3545"})

    # ── Load case results ──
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
                        'Click "Run AI Diagnosis" above to generate insights.',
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
                    'No AI insights in this case yet. Click "Run AI Diagnosis" to generate them.',
                    style={"color": "#6c757d", "fontStyle": "italic", "marginBottom": "16px"},
                ),
            ]
            if findings:
                parts.append(html.H4("Current Findings (without AI):"))
                for f in findings[:15]:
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
                                    style={
                                        "margin": "4px 0 0 0",
                                        "color": "#6c757d",
                                        "fontSize": "13px",
                                    },
                                ),
                                *_evidence_block(f.get("evidence", [])),
                                *_commands_block(f.get("recommended_commands", [])),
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

        # ── Has AI insights ──
        children = [html.H3(f"AI Analysis \u2014 {case_id}", style={"marginBottom": "16px"})]

        if ai_summary:
            children.append(
                html.Div(
                    [
                        html.H4("\U0001f9e0 AI Summary", style={"marginBottom": "8px"}),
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
                        html.H4("\U0001f50d Likely Root Causes", style={"marginBottom": "8px"}),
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
                        html.H4("\u2705 Suggested Next Steps", style={"marginBottom": "8px"}),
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

        # Show the underlying findings too
        findings = data.get("findings", [])
        if findings:
            children.append(html.H4("Underlying Findings", style={"marginTop": "8px", "marginBottom": "8px"}))
            for f in findings[:15]:
                sev = f.get("severity", "info")
                sc = _sev_color(sev)
                children.append(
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
                            *_evidence_block(f.get("evidence", [])),
                        ],
                        style={
                            "padding": "10px",
                            "borderLeft": f"3px solid {sc}",
                            "marginBottom": "6px",
                            "background": "#fff",
                            "borderRadius": "4px",
                        },
                    )
                )

        return html.Div(children)

    # ── Re-run diagnosis ──
    @app.callback(
        Output("ai-rerun-status", "children"),
        Input("ai-rerun-btn", "n_clicks"),
        State("ai-case-select", "value"),
        prevent_initial_call=True,
    )
    def rerun_diagnosis(n_clicks, case_id):
        if not case_id:
            return html.Span("Select a case first.", style={"color": "#dc3545"})

        # Check AI config
        ai = get_ai_settings()
        if not ai.enabled or ai.provider == "none":
            return html.Div(
                [
                    html.Span(
                        "\u26a0 AI is not configured. ",
                        style={"color": "#fd7e14", "fontWeight": "bold"},
                    ),
                    html.Span(
                        "Set Provider and API Key above, then save settings before running.",
                        style={"fontSize": "13px"},
                    ),
                ]
            )
        if not ai.api_key:
            return html.Div(
                [
                    html.Span(
                        "\u26a0 No API key configured. ",
                        style={"color": "#fd7e14", "fontWeight": "bold"},
                    ),
                    html.Span(
                        "Paste your API key above and save settings first.",
                        style={"fontSize": "13px"},
                    ),
                ]
            )

        try:
            env = dict(__import__("os").environ)
            # Ensure the subprocess has the API key
            if ai.api_key and "ANTHROPIC_API_KEY" not in env:
                env["ANTHROPIC_API_KEY"] = ai.api_key

            result = subprocess.run(
                [_tracelens_bin(), "diagnose", case_id],
                capture_output=True,
                text=True,
                timeout=120,
                env=env,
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


# ── Helpers ──────────────────────────────────────────────────


def _check_provider(provider: str) -> bool:
    if provider == "anthropic":
        try:
            from tracelens.ai.anthropic_provider import AnthropicProvider

            p = AnthropicProvider()
            return p.is_available()
        except Exception:
            return False
    return False


def _evidence_block(evidence: list[str]) -> list:
    if not evidence:
        return []
    return [
        html.Details(
            [
                html.Summary(
                    f"Evidence ({len(evidence)})",
                    style={"cursor": "pointer", "fontSize": "12px", "color": "#17a2b8"},
                ),
                html.Ul(
                    [html.Li(e[:200], style={"fontSize": "12px"}) for e in evidence[:5]],
                    style={"marginTop": "4px"},
                ),
            ],
            style={"marginTop": "4px"},
        )
    ]


def _commands_block(commands: list[str]) -> list:
    if not commands:
        return []
    return [
        html.Div(
            [
                html.Span(
                    "Suggested: ",
                    style={"fontSize": "11px", "color": "#6c757d"},
                ),
                *[
                    html.Code(
                        cmd,
                        style={
                            "fontSize": "11px",
                            "background": "#e9ecef",
                            "padding": "1px 6px",
                            "borderRadius": "3px",
                            "marginRight": "4px",
                        },
                    )
                    for cmd in commands[:3]
                ],
            ],
            style={"marginTop": "4px"},
        )
    ]


def _sev_color(sev: str) -> str:
    return {
        "critical": "#dc3545",
        "warning": "#f39c12",
        "info": "#3498db",
        "ok": "#28a745",
    }.get(sev, "#6c757d")
