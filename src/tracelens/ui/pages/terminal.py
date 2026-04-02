"""Terminal — run TraceLens commands from the dashboard."""

from __future__ import annotations

import re
import subprocess
import sys

from dash import Input, Output, State, dcc, html, no_update

# Whitelisted commands — only these can be run from the UI
COMMANDS = {
    "capture": {
        "label": "Capture",
        "desc": "Collect system evidence into a new case",
        "args": ["capture"],
        "params": [
            {"id": "term-capture-since", "label": "Since", "placeholder": "e.g. 1 hour ago", "flag": "--since"},
            {"id": "term-capture-unit", "label": "Unit", "placeholder": "e.g. nginx.service", "flag": "--unit"},
            {"id": "term-capture-tag", "label": "Tag", "placeholder": "e.g. web-crash", "flag": "--tag"},
        ],
    },
    "diagnose": {
        "label": "Diagnose",
        "desc": "Analyze live system or a captured case",
        "args": ["diagnose"],
        "params": [
            {
                "id": "term-diag-case",
                "label": "Case ID",
                "placeholder": "latest or case ID (blank = live)",
                "positional": True,
            },
            {"id": "term-diag-since", "label": "Since", "placeholder": "e.g. 2 hours ago", "flag": "--since"},
            {"id": "term-diag-unit", "label": "Unit", "placeholder": "e.g. sshd.service", "flag": "--unit"},
        ],
    },
    "report": {
        "label": "Report",
        "desc": "Generate a report from a captured case",
        "args": ["report"],
        "params": [
            {"id": "term-report-case", "label": "Case ID", "placeholder": "latest", "positional": True},
            {"id": "term-report-fmt", "label": "Format", "placeholder": "md, html, json, text", "flag": "--format"},
        ],
    },
    "doctor": {
        "label": "Doctor",
        "desc": "Check environment health and permissions",
        "args": ["doctor"],
        "params": [],
    },
    "list": {
        "label": "List Cases",
        "desc": "Show all captured cases",
        "args": ["list"],
        "params": [],
    },
    "ai-status": {
        "label": "AI Status",
        "desc": "Show AI provider configuration",
        "args": ["ai", "status"],
        "params": [],
    },
    "diff": {
        "label": "Diff",
        "desc": "Compare two captured cases",
        "args": ["diff"],
        "params": [
            {"id": "term-diff-a", "label": "Case A", "placeholder": "first case ID", "positional": True},
            {"id": "term-diff-b", "label": "Case B", "placeholder": "second case ID", "positional": True},
        ],
    },
}

# Regex for safe parameter values — alphanumeric, dots, dashes, underscores, spaces, colons
_SAFE_PARAM = re.compile(r"^[a-zA-Z0-9_.\-: /]+$")
_MAX_PARAM_LEN = 100


def layout():
    cmd_buttons = []
    for key, cmd in COMMANDS.items():
        cmd_buttons.append(
            html.Button(
                cmd["label"],
                id={"type": "term-cmd-btn", "index": key},
                n_clicks=0,
                style={
                    "padding": "10px 20px",
                    "cursor": "pointer",
                    "borderRadius": "6px",
                    "border": "2px solid #212529",
                    "background": "#212529",
                    "color": "white",
                    "fontSize": "14px",
                    "fontWeight": "bold",
                },
            )
        )

    return html.Div(
        [
            html.H2("Command Runner"),
            html.P(
                "Run TraceLens diagnostic commands directly from the dashboard.",
                style={"color": "#6c757d", "marginBottom": "16px"},
            ),
            # Command buttons
            html.Div(
                cmd_buttons,
                style={"display": "flex", "gap": "10px", "flexWrap": "wrap", "marginBottom": "20px"},
            ),
            # Selected command info + params
            html.Div(id="term-command-area"),
            # Run button
            html.Div(
                [
                    html.Button(
                        "Run Command",
                        id="term-run-btn",
                        n_clicks=0,
                        style={
                            "padding": "12px 32px",
                            "cursor": "pointer",
                            "borderRadius": "6px",
                            "border": "none",
                            "background": "#28a745",
                            "color": "white",
                            "fontSize": "16px",
                            "fontWeight": "bold",
                            "marginTop": "12px",
                        },
                    ),
                ]
            ),
            # Output
            html.Div(id="term-output", style={"marginTop": "20px"}),
            # Hidden store for selected command
            dcc.Store(id="term-selected-cmd", data=None),
        ]
    )


def register_callbacks(app):
    from dash import ALL, ctx

    @app.callback(
        [Output("term-selected-cmd", "data"), Output("term-command-area", "children")],
        Input({"type": "term-cmd-btn", "index": ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def select_command(n_clicks_list):
        if not ctx.triggered_id:
            return no_update, no_update

        cmd_key = ctx.triggered_id["index"]
        cmd = COMMANDS.get(cmd_key)
        if not cmd:
            return no_update, no_update

        # Build parameter inputs
        param_inputs = []
        for p in cmd["params"]:
            param_inputs.append(
                html.Div(
                    [
                        html.Label(
                            p["label"],
                            style={"fontSize": "13px", "fontWeight": "bold", "marginBottom": "4px", "display": "block"},
                        ),
                        dcc.Input(
                            id=p["id"],
                            type="text",
                            placeholder=p["placeholder"],
                            style={
                                "width": "250px",
                                "padding": "6px 10px",
                                "borderRadius": "4px",
                                "border": "1px solid #ced4da",
                            },
                        ),
                    ],
                    style={"marginBottom": "10px"},
                )
            )

        return cmd_key, html.Div(
            [
                html.Div(
                    [
                        html.H3(cmd["label"], style={"margin": "0", "display": "inline-block"}),
                        html.Span(f"  —  {cmd['desc']}", style={"color": "#6c757d", "marginLeft": "8px"}),
                    ]
                ),
                html.Code(
                    f"tracelens {' '.join(cmd['args'])} ...",
                    style={"display": "block", "margin": "8px 0 16px 0", "color": "#17a2b8", "fontSize": "14px"},
                ),
                *param_inputs,
            ],
            style={
                "background": "white",
                "padding": "20px",
                "borderRadius": "8px",
                "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                "marginBottom": "8px",
            },
        )

    @app.callback(
        Output("term-output", "children"),
        Input("term-run-btn", "n_clicks"),
        State("term-selected-cmd", "data"),
        # We need to grab all possible param inputs
        *[State(p["id"], "value") for cmd in COMMANDS.values() for p in cmd["params"]],
        prevent_initial_call=True,
    )
    def run_command(n_clicks, cmd_key, *param_values):
        if not cmd_key:
            return html.P("Select a command first.", style={"color": "#6c757d"})

        cmd = COMMANDS.get(cmd_key)
        if not cmd:
            return html.P("Unknown command.", style={"color": "#dc3545"})

        # Build command args
        args = list(cmd["args"])

        # Map param values to the correct params for this command
        all_params = [p for c in COMMANDS.values() for p in c["params"]]
        param_map = {}
        for i, p in enumerate(all_params):
            if i < len(param_values) and param_values[i]:
                param_map[p["id"]] = str(param_values[i]).strip()

        for p in cmd["params"]:
            val = param_map.get(p["id"], "")
            if not val:
                continue
            # Validate parameter value
            if len(val) > _MAX_PARAM_LEN:
                return html.P(f"Parameter too long: {p['label']}", style={"color": "#dc3545"})
            if not _SAFE_PARAM.match(val):
                return html.P(f"Invalid characters in: {p['label']}", style={"color": "#dc3545"})
            if p.get("positional"):
                args.append(val)
            else:
                args.extend([p["flag"], val])

        # Run
        full_cmd = [sys.executable, "-m", "tracelens", *args]
        display_cmd = f"tracelens {' '.join(args)}"

        try:
            result = subprocess.run(
                full_cmd,
                capture_output=True,
                text=True,
                timeout=120,
                env=None,  # inherit environment
            )
            output = result.stdout + result.stderr
            # Strip ANSI color codes for clean display
            output = re.sub(r"\x1b\[[0-9;]*m", "", output)
            # Also strip rich markup that leaked through
            output = re.sub(r"\[/?[a-z_ ]+\]", "", output)

            success = result.returncode == 0
            return html.Div(
                [
                    html.Div(
                        [
                            html.Span(
                                "\u2713 SUCCESS" if success else "\u2717 FAILED",
                                style={
                                    "color": "#28a745" if success else "#dc3545",
                                    "fontWeight": "bold",
                                    "marginRight": "12px",
                                },
                            ),
                            html.Code(display_cmd, style={"color": "#17a2b8"}),
                        ],
                        style={"marginBottom": "8px"},
                    ),
                    html.Pre(
                        output[-5000:] if output else "(no output)",
                        style={
                            "background": "#1e1e1e",
                            "color": "#d4d4d4",
                            "padding": "16px",
                            "borderRadius": "6px",
                            "overflow": "auto",
                            "maxHeight": "500px",
                            "fontSize": "13px",
                            "lineHeight": "1.5",
                            "whiteSpace": "pre-wrap",
                        },
                    ),
                ],
                style={
                    "background": "white",
                    "padding": "16px",
                    "borderRadius": "8px",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
                },
            )
        except subprocess.TimeoutExpired:
            return html.Div(
                [
                    html.Span(
                        "\u23f1 Command timed out (120s limit)", style={"color": "#dc3545", "fontWeight": "bold"}
                    ),
                    html.Code(display_cmd, style={"display": "block", "marginTop": "4px", "color": "#6c757d"}),
                ]
            )
        except Exception as e:
            return html.Span(f"Error: {e}", style={"color": "#dc3545"})
