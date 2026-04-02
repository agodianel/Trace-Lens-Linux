# Service Mode

TraceLens can run as an optional systemd service for continuous background monitoring.

## User Service (no root)

```bash
tracelens service install
tracelens service enable
```

Or manually:

```bash
systemctl --user enable --now tracelens.service
```

## System Service (root)

```bash
sudo tracelens service install
sudo tracelens service enable
```

Or manually:

```bash
sudo cp packaging/systemd/tracelens.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now tracelens.service
```

## What the service does

- Periodically captures system evidence (default: every 5 minutes)
- Creates auto-tagged cases
- Detects failures and creates evidence snapshots
- Stores everything in the local data directory

## What the service does NOT do

- Send data remotely
- Require AI API keys
- Consume excessive resources
- Break systems with aggressive polling

## Management

```bash
tracelens service status    # Check service state
tracelens service logs      # View recent service logs
tracelens service disable   # Stop and disable
```

## Configuration

In `~/.local/share/tracelens/config/settings.toml`:

```toml
[service]
polling_interval = 300  # seconds between captures
```
