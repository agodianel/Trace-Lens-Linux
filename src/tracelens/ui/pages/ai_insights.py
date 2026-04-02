"""AI Insights dashboard page (optional)."""

from __future__ import annotations

import dash
from dash import html, dcc

from tracelens.config import get_ai_settings


def layout():
    ai = get_ai_settings()

    if not ai.enabled or ai.provider == "none":
        return html.Div([
            html.H2("AI Insights"),
            html.Div([
                html.H3("AI is not configured", style={"color": "#6c757d"}),
                html.P("TraceLens works fully without AI. This page provides optional AI-powered analysis."),
                html.P("To enable AI insights:"),
                html.Ol([
                    html.Li("Set your API key as an environment variable (e.g. ANTHROPIC_API_KEY)"),
                    html.Li("Update your config to enable AI:"),
                ]),
                html.Pre(
                    '[ai]\nenabled = true\nprovider = "anthropic"',
                    style={"background": "#1e1e1e", "color": "#d4d4d4", "padding": "12px",
                           "borderRadius": "6px", "fontSize": "13px"},
                ),
                html.Div([
                    html.P("⚠️ AI outputs are advisory only. Always verify against evidence.",
                           style={"color": "#6c757d", "fontStyle": "italic", "marginTop": "16px"}),
                ]),
            ], style={
                "background": "white", "padding": "24px", "borderRadius": "8px",
                "boxShadow": "0 1px 3px rgba(0,0,0,0.1)", "maxWidth": "600px",
            }),
        ])

    return html.Div([
        html.H2("AI Insights"),
        html.Div([
            html.P(f"Provider: {ai.provider}", style={"color": "#17a2b8"}),
            html.P("⚠️ AI output is advisory only. Verify findings against evidence.",
                   style={"color": "#6c757d", "fontStyle": "italic", "background": "#fff8e1",
                          "padding": "8px 12px", "borderRadius": "4px"}),
        ], style={"marginBottom": "16px"}),
        html.P("Run 'tracelens diagnose' with AI enabled to generate insights.",
               style={"color": "#6c757d"}),
    ])


def register_callbacks(app):
    pass
