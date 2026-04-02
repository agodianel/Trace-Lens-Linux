"""Diff dashboard page — rich side-by-side case comparison."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import plotly.graph_objects as go
from dash import Input, Output, State, dcc, html

from tracelens.schemas.events import JournalEvent, Priority
from tracelens.schemas.findings import DiagnosisResult, Severity
from tracelens.storage import list_cases, load_case_findings, load_case_metadata, resolve_case


def layout():
    cases = list_cases()
    options = [{"label": f"{c.case_id}  ({c.hostname})", "value": c.case_id} for c in cases]

    return html.Div(
        [
            html.H2("Case Diff"),
            html.P(
                "Compare two captured cases side-by-side: metadata, findings, resources, services, and log statistics.",
                style={"color": "#6c757d", "marginBottom": "16px"},
            ),
            html.Div(
                [
                    html.Div(
                        [
                            html.Label("Case A (baseline):", style={"fontSize": "13px", "fontWeight": "bold"}),
                            dcc.Dropdown(
                                id="diff-case-a",
                                options=options,
                                placeholder="Select baseline case...",
                                style={"width": "320px"},
                            ),
                        ],
                        style={"display": "inline-block", "marginRight": "24px"},
                    ),
                    html.Div(
                        [
                            html.Label("Case B (comparison):", style={"fontSize": "13px", "fontWeight": "bold"}),
                            dcc.Dropdown(
                                id="diff-case-b",
                                options=options,
                                placeholder="Select comparison case...",
                                style={"width": "320px"},
                            ),
                        ],
                        style={"display": "inline-block", "marginRight": "24px"},
                    ),
                    html.Button(
                        "Compare",
                        id="diff-compare",
                        n_clicks=0,
                        style={
                            "padding": "8px 24px",
                            "cursor": "pointer",
                            "verticalAlign": "bottom",
                            "borderRadius": "6px",
                            "border": "none",
                            "background": "#17a2b8",
                            "color": "white",
                            "fontWeight": "bold",
                        },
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
        if case_a == case_b:
            return html.P("Select two different cases.", style={"color": "#fd7e14"})

        dir_a = resolve_case(case_a)
        dir_b = resolve_case(case_b)
        if not dir_a or not dir_b:
            return html.P("Case not found.", style={"color": "red"})

        meta_a = load_case_metadata(dir_a)
        meta_b = load_case_metadata(dir_b)
        find_a = load_case_findings(dir_a)
        find_b = load_case_findings(dir_b)

        sections: list = []

        # 1. Metadata comparison
        sections.append(_metadata_section(meta_a, meta_b, case_a, case_b))

        # 2. Findings comparison
        sections.append(_findings_section(find_a, find_b, case_a, case_b))

        # 3. Resource comparison
        snap_a = _load_json(dir_a / "system_snapshot.json")
        snap_b = _load_json(dir_b / "system_snapshot.json")
        if snap_a and snap_b:
            sections.append(_resources_section(snap_a, snap_b, case_a, case_b))

        # 4. Service state diff
        svcs_a = _load_json(dir_a / "services.json")
        svcs_b = _load_json(dir_b / "services.json")
        if svcs_a is not None and svcs_b is not None:
            sections.append(_services_section(svcs_a, svcs_b, case_a, case_b))

        # 5. Journal log statistics
        journal_a = _load_journal_stats(dir_a)
        journal_b = _load_journal_stats(dir_b)
        if journal_a or journal_b:
            sections.append(_journal_stats_section(journal_a, journal_b, case_a, case_b))

        return html.Div(sections)


# ── Metadata ─────────────────────────────────────────────────


def _metadata_section(meta_a, meta_b, id_a: str, id_b: str) -> html.Div:
    rows = [
        _diff_row("Case ID", meta_a.case_id, meta_b.case_id),
        _diff_row("Hostname", meta_a.hostname, meta_b.hostname),
        _diff_row("Kernel", meta_a.kernel, meta_b.kernel),
        _diff_row("Distro", meta_a.distro, meta_b.distro),
        _diff_row("Created", str(meta_a.created_at)[:19], str(meta_b.created_at)[:19]),
        _diff_row("Tags", ", ".join(meta_a.tags) or "\u2014", ", ".join(meta_b.tags) or "\u2014"),
    ]
    return _table_section("System Metadata", id_a, id_b, rows)


# ── Findings ─────────────────────────────────────────────────


def _findings_section(find_a, find_b, id_a: str, id_b: str) -> html.Div:
    if not find_a and not find_b:
        return html.Div(
            html.P("No diagnosis results in either case.", style={"color": "#6c757d"}),
            style={"marginBottom": "20px"},
        )

    parts: list = []

    # Severity & count summary
    sev_a = find_a.overall_severity.value if find_a else "n/a"
    sev_b = find_b.overall_severity.value if find_b else "n/a"
    count_a = str(len(find_a.findings)) if find_a else "0"
    count_b = str(len(find_b.findings)) if find_b else "0"

    rows = [
        _diff_row("Overall Severity", sev_a, sev_b),
        _diff_row("Finding Count", count_a, count_b),
    ]

    if find_a and find_b:
        patterns_a = {f.pattern for f in find_a.findings}
        patterns_b = {f.pattern for f in find_b.findings}
        new_p = patterns_b - patterns_a
        resolved_p = patterns_a - patterns_b
        persistent = patterns_a & patterns_b

        if new_p:
            rows.append(_diff_row("\u2757 New Issues", "\u2014", ", ".join(new_p), highlight="red"))
        if resolved_p:
            rows.append(_diff_row("\u2705 Resolved", ", ".join(resolved_p), "\u2014", highlight="green"))
        if persistent:
            rows.append(_diff_row("\u26a0 Persistent", ", ".join(persistent), ", ".join(persistent)))

    parts.append(_table_section("Diagnosis Findings", id_a, id_b, rows))

    # Side-by-side findings detail
    if find_a and find_b and (find_a.findings or find_b.findings):
        parts.append(_findings_detail(find_a, find_b, id_a, id_b))

    return html.Div(parts)


def _findings_detail(find_a: DiagnosisResult, find_b: DiagnosisResult, id_a: str, id_b: str) -> html.Div:
    sev_order = {Severity.CRITICAL: 0, Severity.WARNING: 1, Severity.INFO: 2, Severity.OK: 3}
    sev_colors = {"critical": "#dc3545", "warning": "#f39c12", "info": "#3498db", "ok": "#28a745"}

    def _finding_card(f) -> html.Div:
        sc = sev_colors.get(f.severity.value, "#6c757d")
        return html.Div(
            [
                html.Span(
                    f.severity.value.upper(),
                    style={
                        "background": sc,
                        "color": "white",
                        "padding": "2px 8px",
                        "borderRadius": "4px",
                        "fontSize": "11px",
                        "fontWeight": "bold",
                        "marginRight": "6px",
                    },
                ),
                html.Strong(f.title, style={"fontSize": "13px"}),
                html.P(
                    f.summary[:200],
                    style={"margin": "4px 0 0 0", "color": "#6c757d", "fontSize": "12px"},
                ),
            ],
            style={
                "padding": "8px",
                "borderLeft": f"3px solid {sc}",
                "marginBottom": "6px",
                "background": "#fff",
                "borderRadius": "4px",
            },
        )

    all_findings_a = sorted(find_a.findings, key=lambda f: sev_order.get(f.severity, 3))
    all_findings_b = sorted(find_b.findings, key=lambda f: sev_order.get(f.severity, 3))

    return html.Div(
        [
            html.H4("Findings Detail (side-by-side)", style={"marginBottom": "8px"}),
            html.Div(
                [
                    html.Div(
                        [
                            html.H5(id_a, style={"color": "#17a2b8", "marginBottom": "8px"}),
                            *(
                                [_finding_card(f) for f in all_findings_a]
                                if all_findings_a
                                else [html.P("No findings.", style={"color": "#6c757d"})]
                            ),
                        ],
                        style={"flex": "1", "minWidth": "300px"},
                    ),
                    html.Div(
                        [
                            html.H5(id_b, style={"color": "#28a745", "marginBottom": "8px"}),
                            *(
                                [_finding_card(f) for f in all_findings_b]
                                if all_findings_b
                                else [html.P("No findings.", style={"color": "#6c757d"})]
                            ),
                        ],
                        style={"flex": "1", "minWidth": "300px"},
                    ),
                ],
                style={"display": "flex", "gap": "24px", "flexWrap": "wrap"},
            ),
        ],
        style={
            "background": "#f8f9fa",
            "padding": "16px",
            "borderRadius": "8px",
            "marginBottom": "20px",
        },
    )


# ── Resources ────────────────────────────────────────────────


def _resources_section(snap_a: dict, snap_b: dict, id_a: str, id_b: str) -> html.Div:
    ra = snap_a.get("resources", {})
    rb = snap_b.get("resources", {})
    if not ra and not rb:
        return html.Div()

    rows: list = []

    for key, label, fmt in [
        ("load_1", "Load 1m", ".2f"),
        ("load_5", "Load 5m", ".2f"),
        ("load_15", "Load 15m", ".2f"),
    ]:
        va = ra.get(key, 0)
        vb = rb.get(key, 0)
        delta = vb - va
        sign = "+" if delta > 0 else ""
        rows.append(_diff_row_delta(label, f"{va:{fmt}}", f"{vb:{fmt}}", f"{sign}{delta:{fmt}}"))

    # Memory
    ma = ra.get("mem_used_kb", 0) // 1024
    mb = rb.get("mem_used_kb", 0) // 1024
    rows.append(_diff_row_delta("Memory Used (MB)", str(ma), str(mb), f"{'+' if mb - ma > 0 else ''}{mb - ma}"))

    mt_a = ra.get("mem_total_kb", 0) // 1024
    mt_b = rb.get("mem_total_kb", 0) // 1024
    rows.append(_diff_row("Memory Total (MB)", str(mt_a), str(mt_b)))

    # Swap
    sa = ra.get("swap_used_kb", 0) // 1024
    sb = rb.get("swap_used_kb", 0) // 1024
    rows.append(_diff_row_delta("Swap Used (MB)", str(sa), str(sb), f"{'+' if sb - sa > 0 else ''}{sb - sa}"))

    # Filesystem comparison
    fs_a = {f["mountpoint"]: f for f in ra.get("filesystems", [])}
    fs_b = {f["mountpoint"]: f for f in rb.get("filesystems", [])}
    for mp in sorted(set(list(fs_a.keys()) + list(fs_b.keys()))):
        pct_a = f"{fs_a[mp]['use_percent']:.0f}%" if mp in fs_a else "n/a"
        pct_b = f"{fs_b[mp]['use_percent']:.0f}%" if mp in fs_b else "n/a"
        rows.append(_diff_row(f"Disk {mp}", pct_a, pct_b))

    return _table_section_with_delta("Resource Comparison", id_a, id_b, rows)


# ── Services ─────────────────────────────────────────────────


def _services_section(svcs_a: list, svcs_b: list, id_a: str, id_b: str) -> html.Div:
    names_a = {s["name"] for s in svcs_a if isinstance(s, dict)}
    names_b = {s["name"] for s in svcs_b if isinstance(s, dict)}

    failed_a = {s["name"] for s in svcs_a if isinstance(s, dict) and s.get("active_state") == "failed"}
    failed_b = {s["name"] for s in svcs_b if isinstance(s, dict) and s.get("active_state") == "failed"}

    new_failures = failed_b - failed_a
    recovered = failed_a - failed_b
    still_failed = failed_a & failed_b
    new_services = names_b - names_a
    removed_services = names_a - names_b

    parts: list = [html.H3("Service Changes", style={"marginBottom": "12px"})]

    summary_cards = [
        _stat_card("Total A", str(len(names_a)), "#17a2b8"),
        _stat_card("Total B", str(len(names_b)), "#17a2b8"),
        _stat_card("New Failures", str(len(new_failures)), "#dc3545" if new_failures else "#28a745"),
        _stat_card("Recovered", str(len(recovered)), "#28a745" if recovered else "#6c757d"),
        _stat_card("Still Failed", str(len(still_failed)), "#fd7e14" if still_failed else "#28a745"),
    ]
    parts.append(
        html.Div(summary_cards, style={"display": "flex", "gap": "12px", "flexWrap": "wrap", "marginBottom": "12px"})
    )

    if new_failures:
        parts.append(_service_list("\u2757 New Failures", sorted(new_failures), "#dc3545"))
    if recovered:
        parts.append(_service_list("\u2705 Recovered", sorted(recovered), "#28a745"))
    if still_failed:
        parts.append(_service_list("\u26a0 Still Failing", sorted(still_failed), "#fd7e14"))
    if new_services:
        parts.append(_service_list("\u2795 New Services", sorted(list(new_services)[:20]), "#17a2b8"))
    if removed_services:
        parts.append(_service_list("\u2796 Removed Services", sorted(list(removed_services)[:20]), "#6c757d"))

    if not new_failures and not recovered and not still_failed:
        parts.append(html.P("No service state changes detected.", style={"color": "#6c757d"}))

    return html.Div(parts, style={"marginBottom": "20px"})


def _service_list(title: str, names: list[str], color: str) -> html.Div:
    return html.Div(
        [
            html.Strong(title, style={"color": color, "fontSize": "13px"}),
            html.Div(
                [
                    html.Span(
                        n,
                        style={
                            "display": "inline-block",
                            "background": "#f8f9fa",
                            "padding": "2px 8px",
                            "borderRadius": "4px",
                            "fontSize": "12px",
                            "margin": "2px",
                            "fontFamily": "monospace",
                            "borderLeft": f"3px solid {color}",
                        },
                    )
                    for n in names
                ],
                style={"marginTop": "4px"},
            ),
        ],
        style={"marginBottom": "8px"},
    )


# ── Journal statistics ───────────────────────────────────────


def _load_journal_stats(case_dir: Path) -> dict | None:
    path = case_dir / "journal.jsonl"
    if not path.exists():
        return None
    stats: dict = {"total": 0, "priorities": Counter(), "top_units": Counter()}
    try:
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            try:
                ev = JournalEvent.model_validate_json(line)
                stats["total"] += 1
                stats["priorities"][ev.priority.value] += 1
                if ev.unit:
                    stats["top_units"][ev.unit] += 1
            except Exception:
                continue
    except OSError:
        return None
    return stats


def _journal_stats_section(stats_a: dict | None, stats_b: dict | None, id_a: str, id_b: str) -> html.Div:
    parts: list = [html.H3("Journal Log Statistics", style={"marginBottom": "12px"})]

    rows = [
        _diff_row("Total Events", str((stats_a or {}).get("total", 0)), str((stats_b or {}).get("total", 0))),
    ]

    pri_a = (stats_a or {}).get("priorities", Counter())
    pri_b = (stats_b or {}).get("priorities", Counter())
    for p in ["emerg", "alert", "crit", "err", "warning", "notice", "info"]:
        ca, cb = pri_a.get(p, 0), pri_b.get(p, 0)
        if ca or cb:
            rows.append(_diff_row(f"  {p}", str(ca), str(cb)))

    parts.append(_table_section("", id_a, id_b, rows, skip_header_title=True))

    # Bar chart comparing priority distributions
    if pri_a or pri_b:
        levels = ["emerg", "alert", "crit", "err", "warning", "notice", "info"]
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                name=id_a[:20],
                x=levels,
                y=[pri_a.get(l, 0) for l in levels],
                marker_color="rgba(23,162,184,0.7)",
            )
        )
        fig.add_trace(
            go.Bar(
                name=id_b[:20],
                x=levels,
                y=[pri_b.get(l, 0) for l in levels],
                marker_color="rgba(40,167,69,0.7)",
            )
        )
        fig.update_layout(
            barmode="group",
            title="Priority Distribution Comparison",
            height=300,
            margin=dict(t=40, b=40, l=50, r=20),
        )
        parts.append(dcc.Graph(figure=fig, style={"marginBottom": "20px"}))

    return html.Div(parts, style={"marginBottom": "20px"})


# ── Helpers ──────────────────────────────────────────────────


def _load_json(path: Path) -> dict | list | None:
    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception:
            pass
    return None


def _table_section(title: str, id_a: str, id_b: str, rows: list, skip_header_title: bool = False) -> html.Div:
    header_cells = [html.Th("Field"), html.Th(id_a[:30]), html.Th(id_b[:30])]
    children = []
    if title and not skip_header_title:
        children.append(html.H3(title, style={"marginBottom": "8px"}))
    children.append(
        html.Table(
            [
                html.Thead(html.Tr(header_cells, style={"background": "#f6f8fa"})),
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
    )
    return html.Div(children, style={"marginBottom": "20px"})


def _table_section_with_delta(title: str, id_a: str, id_b: str, rows: list) -> html.Div:
    header_cells = [html.Th("Metric"), html.Th(id_a[:30]), html.Th(id_b[:30]), html.Th("Delta")]
    return html.Div(
        [
            html.H3(title, style={"marginBottom": "8px"}),
            html.Table(
                [
                    html.Thead(html.Tr(header_cells, style={"background": "#f6f8fa"})),
                    html.Tbody(rows),
                ],
                style={
                    "width": "100%",
                    "borderCollapse": "collapse",
                    "background": "white",
                    "boxShadow": "0 1px 3px rgba(0,0,0,0.08)",
                    "borderRadius": "6px",
                },
            ),
        ],
        style={"marginBottom": "20px"},
    )


def _diff_row(label: str, val_a: str, val_b: str, highlight: str = "") -> html.Tr:
    style_b: dict = {}
    if highlight == "red":
        style_b = {"color": "#dc3545", "fontWeight": "bold"}
    elif highlight == "green":
        style_b = {"color": "#28a745", "fontWeight": "bold"}
    elif val_a != val_b:
        style_b = {"color": "#fd7e14", "fontWeight": "bold"}

    return html.Tr(
        [
            html.Td(label, style={"fontWeight": "bold", "padding": "8px", "fontSize": "13px"}),
            html.Td(val_a, style={"padding": "8px", "fontSize": "13px"}),
            html.Td(val_b, style={"padding": "8px", "fontSize": "13px", **style_b}),
        ],
        style={"borderBottom": "1px solid #e9ecef"},
    )


def _diff_row_delta(label: str, val_a: str, val_b: str, delta: str) -> html.Tr:
    changed = val_a != val_b
    delta_style: dict = {"padding": "8px", "fontSize": "13px", "fontFamily": "monospace"}
    if changed:
        try:
            d = float(delta.replace("+", ""))
            if d > 0:
                delta_style["color"] = "#dc3545"
            elif d < 0:
                delta_style["color"] = "#28a745"
        except ValueError:
            delta_style["color"] = "#fd7e14"

    return html.Tr(
        [
            html.Td(label, style={"fontWeight": "bold", "padding": "8px", "fontSize": "13px"}),
            html.Td(val_a, style={"padding": "8px", "fontSize": "13px"}),
            html.Td(
                val_b,
                style={
                    "padding": "8px",
                    "fontSize": "13px",
                    **({"color": "#fd7e14", "fontWeight": "bold"} if changed else {}),
                },
            ),
            html.Td(delta if changed else "\u2014", style=delta_style),
        ],
        style={"borderBottom": "1px solid #e9ecef"},
    )


def _stat_card(label: str, value: str, color: str) -> html.Div:
    return html.Div(
        [
            html.Div(value, style={"fontSize": "22px", "fontWeight": "bold", "color": color}),
            html.Div(label, style={"fontSize": "11px", "color": "#6c757d"}),
        ],
        style={
            "background": "white",
            "padding": "12px 20px",
            "borderRadius": "8px",
            "boxShadow": "0 1px 3px rgba(0,0,0,0.1)",
            "textAlign": "center",
            "minWidth": "100px",
        },
    )
