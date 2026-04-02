# Quick Start

Get your first diagnosis in 60 seconds.

## 1. Check your environment

```bash
tracelens doctor
```

Make sure everything shows `✓`. Warnings about optional features (AI, dashboard) are fine.

## 2. Capture system evidence

```bash
tracelens capture
```

This collects a snapshot of:
- Journal logs (last hour by default)
- Kernel ring buffer (`dmesg`)
- systemd unit states
- Running processes
- Memory and disk usage
- Boot session info
- Recent package changes

The case is saved to `~/.local/share/tracelens/cases/YYYYMMDD_HHMMSS/`.

## 3. Diagnose issues

```bash
# Diagnose the case you just captured
tracelens diagnose latest

# Or diagnose the live system directly
tracelens diagnose
```

TraceLens checks for 8 common patterns:
- Service restart loops
- OOM kills
- Disk pressure
- Memory pressure
- Kernel warnings/errors
- High CPU load
- Authentication failures (brute force)
- Error log bursts

## 4. Generate a report

```bash
# Markdown report (great for sharing)
tracelens report latest --format md

# HTML report (open in browser)
tracelens report latest --format html

# Plain text
tracelens report latest --format text
```

## 5. Explore the dashboard

```bash
tracelens ui
```

Opens a local dashboard at `http://localhost:8765` with:
- System overview with health indicators and quick action buttons
- Interactive event timeline with severity stats
- Clickable service list with filters and log viewer
- Filterable log viewer
- Kernel event analysis
- Interactive case browser with inline findings and reports
- Case comparison (diff)
- Built-in command runner (Terminal)
- AI insights viewer

## Next Steps

- [[Capturing Evidence]] — Advanced capture options
- [[Diagnosing Issues]] — Understanding findings
- [[Background Service]] — Continuous monitoring
- [[Comparing Cases]] — Diff two captures
