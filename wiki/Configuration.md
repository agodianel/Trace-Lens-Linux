# Configuration

TraceLens is configured entirely through environment variables. No config files are required.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `TRACELENS_DATA_DIR` | `~/.local/share/tracelens` | Where cases, reports, and data are stored |
| `TRACELENS_LOG_LEVEL` | `WARNING` | Logging verbosity: `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `TRACELENS_DEFAULT_SINCE` | `1h` | Default time window for captures |
| `TRACELENS_AI_PROVIDER` | `disabled` | AI provider: `disabled`, `anthropic` |
| `TRACELENS_AI_MODEL` | `claude-sonnet-4-20250514` | Model to use for AI analysis |
| `TRACELENS_REDACT_PATTERNS` | _(empty)_ | Extra regex patterns for redaction, comma-separated |
| `TRACELENS_DASHBOARD_PORT` | `8050` | Port for the local dashboard |
| `TRACELENS_DASHBOARD_HOST` | `127.0.0.1` | Dashboard bind address (keep as localhost) |
| `ANTHROPIC_API_KEY` | _(none)_ | API key for Anthropic (if AI enabled) |

## Setting Variables

### For the current session

```bash
export TRACELENS_DATA_DIR=/mnt/data/tracelens
tracelens capture
```

### Persistently (in your shell profile)

```bash
# Add to ~/.bashrc or ~/.zshrc
export TRACELENS_DATA_DIR=/mnt/data/tracelens
export TRACELENS_LOG_LEVEL=INFO
```

### In the .env file

Copy the example and edit:

```bash
cp .env.example .env
```

### For the systemd service

```bash
# System service
sudo systemctl edit tracelens.service
# Add:
# [Service]
# Environment="TRACELENS_DATA_DIR=/mnt/data/tracelens"

# User service
systemctl --user edit tracelens.service
```

## Custom Redaction Patterns

Add regex patterns to strip from reports:

```bash
export TRACELENS_REDACT_PATTERNS="my-secret-project,internal\.corp\.com,customer-\d+"
```

These are applied in addition to the built-in patterns (IPs, emails, API keys).

## Data Directory Structure

```
$TRACELENS_DATA_DIR/
├── cases/                    # Captured evidence
│   ├── 20260315_143022/
│   ├── 20260316_090000/
│   └── ...
└── reports/                  # Generated reports
    ├── 20260315_143022.md
    └── 20260315_143022.html
```
