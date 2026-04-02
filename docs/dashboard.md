# Dashboard

TraceLens includes a local browser dashboard built with Dash and Plotly.

## Launch

```bash
tracelens ui              # Start at default port 8765
tracelens ui --open       # Start and open browser
tracelens ui --port 9000  # Custom port
```

## Pages

### Overview
System identity, failed services count, load/memory stats, disk usage chart, and recent cases.

### Timeline
Interactive scatter plot of journal events by priority over time. Filterable by time window and unit.

### Services
Systemd service health: failed units with recent logs, service state summary.

### Logs
Filterable log explorer with priority, unit, time range, and keyword search.

### Kernel
Kernel message analysis: OOM events, hardware errors, level distribution chart, recent warnings.

### Reports
List of captured cases with generated report files.

### Diff
Side-by-side case comparison: metadata, findings, new/resolved issues.

### AI Insights
Optional AI-powered analysis (requires API key configuration).
