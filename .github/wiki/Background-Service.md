# Background Service

TraceLens can run as a background service to continuously capture system state, catching transient issues that happen while you're away. On Linux it uses systemd; macOS support uses launchd.

## Quick Setup (User Service)

```bash
# Install and enable the user service
tracelens service enable

# Check status
tracelens service status

# View service logs
tracelens service logs

# Disable
tracelens service disable
```

The user service runs in your login session and captures with your user's permissions.

## System Service (All Users)

```bash
# Install system-wide service (requires sudo)
sudo tracelens service install --system

# Enable and start
sudo systemctl enable --now tracelens.service

# Check status
sudo systemctl status tracelens.service
```

## What the Service Does

When running, TraceLens periodically:

1. Captures a system evidence snapshot
2. Runs the diagnosis engine
3. Stores findings in the case directory

Default interval: every 15 minutes.

## Configuring the Service

### Capture interval

Edit the service environment:

```bash
systemctl --user edit tracelens.service
```

```ini
[Service]
Environment="TRACELENS_CAPTURE_INTERVAL=300"
```

### Data retention

Cases accumulate over time. Configure cleanup:

```bash
# Keep last 7 days of captures (in a future version)
export TRACELENS_RETENTION_DAYS=7
```

## Viewing Historical Captures

After the service has been running:

```bash
# List all captured cases
tracelens list

# Diagnose a specific case
tracelens diagnose 20260315_030000

# Compare two captures
tracelens diff 20260315_020000 20260315_030000

# View in dashboard
tracelens ui
```

## Troubleshooting

### Service won't start

```bash
# Check what went wrong
tracelens service logs

# Verify the Python path is correct
systemctl --user cat tracelens.service | grep ExecStart
```

### High resource usage

The service is designed to be lightweight, but if concerned:

```bash
# Check resource usage
systemctl --user status tracelens.service

# The service uses minimal CPU — only active during captures
```

### Permissions issues

The service runs as your user. If it can't access system logs:

```bash
# Add to systemd-journal group
sudo usermod -aG systemd-journal $USER
# Log out and back in
```
