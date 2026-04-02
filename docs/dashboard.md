# Dashboard

TraceLens includes a local browser dashboard built with Dash and Plotly. Every diagnostic action — capturing evidence, running diagnosis, generating reports — can be performed directly from the browser.

## Launch

```bash
tracelens ui              # Start at default port 8765
tracelens ui --open       # Start and open browser
tracelens ui --port 9000  # Custom port
```

## Pages

### Overview
System identity (hostname, kernel, distro), failed services count, load/memory stats, disk usage chart, and recent cases. Includes **Quick Action buttons** to capture, diagnose, or run doctor directly from the page. Recent cases are clickable and link to the Reports page.

### Timeline
Interactive scatter plot of journal events by severity over time. Filterable by time window and unit. Includes event count statistics (total events, errors, warnings, priority levels). Hover over any dot to see the service name and message.

### Services
Interactive service browser with **name filter** and **state filter** (active/failed/inactive). All services are listed as clickable rows — click any service to see its state details and recent logs in a detail panel below.

### Logs
Filterable log explorer with priority, unit, time range, and keyword search.

### Kernel
Kernel message analysis: OOM events, hardware errors, level distribution chart, recent warnings.

### Reports
**Interactive case browser** with:
- Case dropdown selector showing finding count and severity
- **Action buttons**: Generate MD Report, Generate HTML Report, Run Diagnosis
- Case metadata badges (hostname, kernel, distro, creation time)
- Captured evidence summary (journal entries, kernel messages, services)
- Findings viewer with severity badges and expandable evidence/commands
- AI insights section (summary, root causes, next steps) when available
- Inline report viewer — expand to read report.md/html/json content directly

### Diff
Side-by-side case comparison: metadata, findings, new/resolved issues.

### Terminal
**Built-in command runner** for executing TraceLens commands from the dashboard:
- 7 whitelisted commands: Capture, Diagnose, Report, Doctor, List Cases, AI Status, Diff
- Dynamic parameter inputs for each command
- Live output display with success/failure indicators
- Security: whitelisted commands only, parameter validation, no shell execution

### AI Insights
AI-powered analysis viewer with:
- Case selector dropdown to view any case's AI insights
- "Re-run Diagnosis with AI" button to regenerate analysis
- Displays AI summary, likely root causes, and suggested next steps
- Falls back to showing regular findings when AI insights aren't available
- Requires API key configuration (`tracelens ai activate`)
