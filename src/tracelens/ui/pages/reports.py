"""Reports dashboard page — interactive case browser."""

from __future__ import annotations

import json

from dash import Input, Output, State, dcc, html, no_update

from tracelens.storage import list_cases, load_case_findings, resolve_case


def _tracelens_bin() -> str:
    """Return the path to the tracelens entry-point script."""
    import sys
    from pathlib import Path as _Path

    return str(_Path(sys.executable).parent / "tracelens")


def layout():
    cases = list_cases()
    options = [
        {
            "label": f"{c.case_id}  ({c.finding_count} findings, {c.max_severity})",
            "value": c.case_id,
        }
        for c in cases
    ]

    return (
        html.Div(
            [
                html.H2("Case Explorer"),
                html.Div(
                    [
                        html.Div(
                            [
                                html.Label(
                                    "Select a case:",
                                    style={"fontWeight": "bold", "marginBottom": "6px", "display": "block"},
                                ),
                                dcc.Dropdown(
                                    id="reports-case-select",
                                    options=options,
                                    value=cases[0].case_id if cases else None,
                                    placeholder="Choose a captured case...",
                                    style={"marginBottom": "12px"},
                                ),
                            ],
                            style={"flex": "1"},
                        ),
                        html.Div(
                            [
                                html.Button(
                                    "Generate MD Report",
                                    id="reports-gen-md",
                                    n_clicks=0,
                                    style=_btn_style("#17a2b8"),
                                ),
                                html.Button(
                                    "Generate HTML Report",
                                    id="reports-gen-html",
                                    n_clicks=0,
                                    style=_btn_style("#6f42c1"),
                                ),
                                html.Button(
                                    "Run Diagnosis",
                                    id="reports-run-diag",
                                    n_clicks=0,
                                    style=_btn_style("#fd7e14"),
                                ),
                            ],
                            style={"display": "flex", "gap": "8px", "alignItems": "flex-end"},
                        ),
                    ],
                    style={
                        "display": "flex",
                        "gap": "16px",
                        "marginBottom": "16px",
                        "flexWrap": "wrap",
                        "alignItems": "flex-end",
                    },
                ),
                html.Div(id="reports-action-status", style={"marginBottom": "12px"}),
                dcc.Loading(html.Div(id="reports-detail")),
            ]
        )
        if cases
        else html.Div(
            [
                html.H2("Case Explorer"),
                html.Div(
                    [
                        html.P("No cases found yet.", style={"fontSize": "18px", "color": "#6c757d"}),
                        html.P("Capture system data first, then come back to explore."),
                        html.Pre(
                            'tracelens capture --since "1 hour ago"',
                            style={
                                "background": "#1e1e1e",
                                "color": "#d4d4d4",
                                "padding": "12px",
                                "borderRadius": "6px",
                            },
                        ),
                    ],
                    style={
                        "background": "white",
                        "padding": "24px",
                        "borderRadius": "8px",
                        "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                        "maxWidth": "500px",
                    },
                ),
            ]
        )
    )


def register_callbacks(app):
    @app.callback(
        Output("reports-detail", "children"),
        Input("reports-case-select", "value"),
    )
    def show_case_detail(case_id):
        if not case_id:
            return html.P("Select a case to view details.", style={"color": "#6c757d"})

        case_dir = resolve_case(case_id)
        if not case_dir:
            return html.P("Case not found.", style={"color": "#dc3545"})

        sections = []

        # --- Metadata ---
        meta_file = case_dir / "metadata.json"
        if meta_file.exists():
            meta = json.loads(meta_file.read_text())
            sections.append(
                html.Div(
                    [
                        html.H3("Case Info", style={"marginBottom": "12px"}),
                        html.Div(
                            [
                                _info_badge("Case ID", meta.get("case_id", case_id), "#17a2b8"),
                                _info_badge("Hostname", meta.get("hostname", "?"), "#6f42c1"),
                                _info_badge("Kernel", meta.get("kernel", "?"), "#fd7e14"),
                                _info_badge("Distro", meta.get("distro", "?"), "#28a745"),
                                _info_badge("Created", meta.get("created_at", "?")[:19], "#6c757d"),
                            ],
                            style={"display": "flex", "gap": "12px", "flexWrap": "wrap"},
                        ),
                    ],
                    style=_card_style(),
                )
            )

        # --- Evidence summary ---
        evidence = []
        journal_path = case_dir / "journal.jsonl"
        if journal_path.exists():
            count = sum(1 for _ in journal_path.open())
            evidence.append(f"{count} journal entries")
        kernel_path = case_dir / "kernel.jsonl"
        if kernel_path.exists():
            count = sum(1 for _ in kernel_path.open())
            evidence.append(f"{count} kernel messages")
        services_path = case_dir / "services.json"
        if services_path.exists():
            data = json.loads(services_path.read_text())
            evidence.append(f"{len(data)} services")
        if evidence:
            sections.append(
                html.Div(
                    [
                        html.H4("Captured Evidence"),
                        html.Div(
                            [
                                html.Span(
                                    e,
                                    style={
                                        "background": "#e9ecef",
                                        "padding": "4px 12px",
                                        "borderRadius": "16px",
                                        "fontSize": "13px",
                                    },
                                )
                                for e in evidence
                            ],
                            style={"display": "flex", "gap": "8px", "flexWrap": "wrap"},
                        ),
                    ],
                    style=_card_style(),
                )
            )

        # --- Findings ---
        findings_result = load_case_findings(case_dir)
        if findings_result and findings_result.findings:
            finding_cards = []
            for i, f in enumerate(findings_result.findings, 1):
                sev_colors = {"critical": "#dc3545", "warning": "#ffc107", "info": "#17a2b8", "ok": "#28a745"}
                sev_c = sev_colors.get(f.severity.value, "#6c757d")
                finding_cards.append(
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span(
                                        f.severity.value.upper(),
                                        style={
                                            "background": sev_c,
                                            "color": "white",
                                            "padding": "2px 8px",
                                            "borderRadius": "4px",
                                            "fontSize": "11px",
                                            "fontWeight": "bold",
                                            "marginRight": "8px",
                                        },
                                    ),
                                    html.Strong(f.title),
                                ]
                            ),
                            html.P(f.summary, style={"margin": "6px 0 0 0", "color": "#495057", "fontSize": "14px"}),
                            html.Details(
                                [
                                    html.Summary(
                                        "Evidence & Commands",
                                        style={"cursor": "pointer", "fontSize": "13px", "color": "#6c757d"},
                                    ),
                                    html.Div(
                                        [
                                            *[
                                                html.P(
                                                    e, style={"fontSize": "12px", "color": "#6c757d", "margin": "2px 0"}
                                                )
                                                for e in f.evidence[:5]
                                            ],
                                            *[
                                                html.Code(
                                                    c,
                                                    style={
                                                        "display": "block",
                                                        "fontSize": "12px",
                                                        "color": "#17a2b8",
                                                        "margin": "2px 0",
                                                    },
                                                )
                                                for c in f.recommended_commands
                                            ],
                                        ],
                                        style={"paddingLeft": "12px", "marginTop": "6px"},
                                    ),
                                ]
                            )
                            if f.evidence or f.recommended_commands
                            else html.Div(),
                        ],
                        style={
                            "padding": "12px",
                            "borderLeft": f"4px solid {sev_c}",
                            "background": "#fff",
                            "marginBottom": "8px",
                            "borderRadius": "4px",
                            "boxShadow": "0 1px 2px rgba(0,0,0,0.05)",
                        },
                    )
                )

            overall_sev = findings_result.overall_severity.value
            sections.append(
                html.Div(
                    [
                        html.H3(
                            [
                                "Findings ",
                                html.Span(
                                    overall_sev.upper(),
                                    style={
                                        "background": sev_colors.get(overall_sev, "#6c757d"),
                                        "color": "white",
                                        "padding": "2px 10px",
                                        "borderRadius": "4px",
                                        "fontSize": "13px",
                                        "verticalAlign": "middle",
                                        "marginLeft": "8px",
                                    },
                                ),
                            ]
                        ),
                        html.P(findings_result.summary, style={"color": "#6c757d", "marginBottom": "12px"}),
                        *finding_cards,
                    ],
                    style=_card_style(),
                )
            )

            # AI Insights (if present)
            if findings_result.ai_summary or findings_result.ai_root_causes or findings_result.ai_next_steps:
                ai_parts = []
                if findings_result.ai_summary:
                    ai_parts.append(
                        html.Div(
                            [
                                html.H4("AI Summary"),
                                html.P(
                                    findings_result.ai_summary, style={"whiteSpace": "pre-wrap", "lineHeight": "1.6"}
                                ),
                            ],
                            style={"borderLeft": "4px solid #17a2b8", "paddingLeft": "12px", "marginBottom": "12px"},
                        )
                    )
                if findings_result.ai_root_causes:
                    ai_parts.append(
                        html.Div(
                            [
                                html.H4("Root Causes"),
                                html.Ul([html.Li(c) for c in findings_result.ai_root_causes]),
                            ],
                            style={"borderLeft": "4px solid #ffc107", "paddingLeft": "12px", "marginBottom": "12px"},
                        )
                    )
                if findings_result.ai_next_steps:
                    ai_parts.append(
                        html.Div(
                            [
                                html.H4("Suggested Next Steps"),
                                html.Ol([html.Li(s) for s in findings_result.ai_next_steps]),
                            ],
                            style={"borderLeft": "4px solid #28a745", "paddingLeft": "12px", "marginBottom": "12px"},
                        )
                    )
                sections.append(
                    html.Div(
                        [
                            html.H3("AI Insights"),
                            html.P(
                                "Advisory only — verify against evidence.",
                                style={"color": "#6c757d", "fontStyle": "italic", "fontSize": "13px"},
                            ),
                            *ai_parts,
                        ],
                        style={**_card_style(), "background": "#f8f9fa"},
                    )
                )
        elif findings_result is None:
            sections.append(
                html.Div(
                    [
                        html.P("No diagnosis run yet for this case.", style={"color": "#6c757d"}),
                        html.P('Click "Run Diagnosis" above to analyze.', style={"fontSize": "13px"}),
                    ],
                    style=_card_style(),
                )
            )

        # --- Reports ---
        report_files = sorted(case_dir.glob("report.*"))
        if report_files:
            report_tabs = []
            for rf in report_files:
                ext = rf.suffix.lstrip(".")
                try:
                    content = rf.read_text()
                except Exception:
                    content = "(could not read file)"
                report_tabs.append(
                    html.Details(
                        [
                            html.Summary(
                                [
                                    html.Span(f"report.{ext}", style={"fontWeight": "bold", "marginRight": "8px"}),
                                    html.Span(f"{len(content)} chars", style={"fontSize": "12px", "color": "#6c757d"}),
                                ],
                                style={
                                    "cursor": "pointer",
                                    "padding": "8px",
                                    "background": "#f6f8fa",
                                    "borderRadius": "4px",
                                    "marginBottom": "4px",
                                },
                            ),
                            html.Pre(
                                content[:10000],
                                style={
                                    "background": "#1e1e1e",
                                    "color": "#d4d4d4",
                                    "padding": "16px",
                                    "borderRadius": "6px",
                                    "overflow": "auto",
                                    "maxHeight": "500px",
                                    "fontSize": "13px",
                                    "lineHeight": "1.5",
                                },
                            ),
                        ],
                        style={"marginBottom": "8px"},
                    )
                )

            sections.append(
                html.Div(
                    [
                        html.H3("Generated Reports"),
                        *report_tabs,
                    ],
                    style=_card_style(),
                )
            )

        return html.Div(sections)

    @app.callback(
        Output("reports-action-status", "children"),
        Input("reports-gen-md", "n_clicks"),
        Input("reports-gen-html", "n_clicks"),
        Input("reports-run-diag", "n_clicks"),
        State("reports-case-select", "value"),
        prevent_initial_call=True,
    )
    def run_action(md_clicks, html_clicks, diag_clicks, case_id):
        import dash

        if not case_id:
            return html.Span("Select a case first.", style={"color": "#dc3545"})

        trigger = dash.ctx.triggered_id
        if trigger == "reports-gen-md":
            return _run_tracelens_action(["report", case_id, "--format", "md"])
        elif trigger == "reports-gen-html":
            return _run_tracelens_action(["report", case_id, "--format", "html"])
        elif trigger == "reports-run-diag":
            return _run_tracelens_action(["diagnose", case_id])
        return no_update


def _run_tracelens_action(args: list[str]) -> html.Div:
    """Run a tracelens subcommand safely and return status."""
    import subprocess

    try:
        result = subprocess.run(
            [_tracelens_bin(), *args],
            capture_output=True,
            text=True,
            timeout=60,
        )
        output = result.stdout + result.stderr
        if result.returncode == 0:
            return html.Div(
                [
                    html.Span("\u2713 ", style={"color": "#28a745", "fontWeight": "bold"}),
                    html.Span(f"tracelens {' '.join(args)}", style={"fontFamily": "monospace"}),
                    html.Span(" completed successfully", style={"color": "#28a745"}),
                    html.Details(
                        [
                            html.Summary("Output", style={"cursor": "pointer", "fontSize": "13px"}),
                            html.Pre(
                                output[-2000:] if output else "(no output)",
                                style={
                                    "background": "#1e1e1e",
                                    "color": "#d4d4d4",
                                    "padding": "8px",
                                    "borderRadius": "4px",
                                    "fontSize": "12px",
                                    "maxHeight": "200px",
                                    "overflow": "auto",
                                },
                            ),
                        ]
                    )
                    if output.strip()
                    else html.Div(),
                ]
            )
        else:
            return html.Div(
                [
                    html.Span("\u2717 ", style={"color": "#dc3545", "fontWeight": "bold"}),
                    html.Span(f"tracelens {' '.join(args)}", style={"fontFamily": "monospace"}),
                    html.Pre(
                        output[-1000:] if output else "(no output)",
                        style={
                            "background": "#fff5f5",
                            "color": "#dc3545",
                            "padding": "8px",
                            "borderRadius": "4px",
                            "fontSize": "12px",
                        },
                    ),
                ]
            )
    except subprocess.TimeoutExpired:
        return html.Span("Command timed out (60s limit).", style={"color": "#dc3545"})
    except Exception as e:
        return html.Span(f"Error: {e}", style={"color": "#dc3545"})


def _btn_style(color: str) -> dict:
    return {
        "padding": "8px 16px",
        "cursor": "pointer",
        "borderRadius": "4px",
        "border": f"1px solid {color}",
        "background": color,
        "color": "white",
        "fontSize": "13px",
        "fontWeight": "bold",
        "whiteSpace": "nowrap",
    }


def _card_style() -> dict:
    return {
        "background": "white",
        "padding": "20px",
        "borderRadius": "8px",
        "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
        "marginBottom": "16px",
    }


def _info_badge(label: str, value: str, color: str) -> html.Div:
    return html.Div(
        [
            html.Div(label, style={"fontSize": "11px", "color": "#6c757d", "textTransform": "uppercase"}),
            html.Div(value, style={"fontSize": "14px", "fontWeight": "bold", "color": color}),
        ],
        style={
            "background": "#f8f9fa",
            "padding": "8px 14px",
            "borderRadius": "6px",
            "borderTop": f"3px solid {color}",
        },
    )


def _sev_color(sev: str) -> str:
    return {"critical": "#dc3545", "warning": "#ffc107", "info": "#17a2b8", "ok": "#28a745"}.get(sev, "#6c757d")
