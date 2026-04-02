"""TraceLens Dashboard — local Dash web application."""

from __future__ import annotations

import dash
from dash import Dash, dcc, html

from tracelens.ui.pages import (
    ai_insights,
    diff,
    kernel,
    logs,
    overview,
    reports,
    services,
    terminal,
    timeline,
)


def create_app() -> Dash:
    app = Dash(
        __name__,
        suppress_callback_exceptions=True,
        title="TraceLens",
        use_pages=False,
    )

    app.layout = html.Div(
        [
            dcc.Location(id="url", refresh=False),
            _navbar(),
            html.Div(
                id="page-content",
                style={
                    "padding": "20px",
                    "maxWidth": "1200px",
                    "margin": "0 auto",
                },
            ),
        ],
        style={
            "fontFamily": ("-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"),
            "background": "#f8f9fa",
            "minHeight": "100vh",
        },
    )

    @app.callback(
        dash.Output("page-content", "children"),
        dash.Input("url", "pathname"),
    )
    def display_page(pathname):
        pages = {
            "/": overview.layout,
            "/overview": overview.layout,
            "/timeline": timeline.layout,
            "/services": services.layout,
            "/logs": logs.layout,
            "/kernel": kernel.layout,
            "/reports": reports.layout,
            "/diff": diff.layout,
            "/terminal": terminal.layout,
            "/ai": ai_insights.layout,
        }
        page_func = pages.get(pathname, overview.layout)
        return page_func()

    # Register callbacks
    overview.register_callbacks(app)
    timeline.register_callbacks(app)
    services.register_callbacks(app)
    logs.register_callbacks(app)
    kernel.register_callbacks(app)
    reports.register_callbacks(app)
    diff.register_callbacks(app)
    terminal.register_callbacks(app)
    ai_insights.register_callbacks(app)

    return app


def _navbar() -> html.Div:
    nav_items = [
        ("Overview", "/"),
        ("Timeline", "/timeline"),
        ("Services", "/services"),
        ("Logs", "/logs"),
        ("Kernel", "/kernel"),
        ("Reports", "/reports"),
        ("Diff", "/diff"),
        ("Terminal", "/terminal"),
        ("AI", "/ai"),
    ]

    return html.Div(
        [
            html.Div(
                [
                    html.H2(
                        "TraceLens",
                        style={
                            "margin": "0",
                            "color": "#fff",
                            "display": "inline-block",
                        },
                    ),
                    html.Span(
                        " Linux Diagnostics",
                        style={"color": "#adb5bd", "marginLeft": "8px"},
                    ),
                ],
                style={"display": "inline-block"},
            ),
            html.Div(
                [
                    dcc.Link(
                        label,
                        href=href,
                        style={
                            "color": "#e9ecef",
                            "textDecoration": "none",
                            "padding": "8px 12px",
                            "borderRadius": "4px",
                            "fontSize": "13px",
                        },
                    )
                    for label, href in nav_items
                ],
                style={
                    "display": "inline-block",
                    "float": "right",
                    "marginTop": "8px",
                },
            ),
        ],
        style={
            "background": "#212529",
            "padding": "12px 24px",
            "marginBottom": "20px",
            "overflow": "hidden",
        },
    )
