# Capturing Evidence

The `tracelens capture` command collects structured evidence from your Linux system into a local case directory.

## Basic Usage

```bash
# Capture current state (last 1 hour of logs)
tracelens capture

# Capture last 24 hours
tracelens capture --since "24 hours ago"

# Capture a specific time range
tracelens capture --since "2026-03-15 14:00" --until "2026-03-15 16:00"
```

## Boot Capture

```bash
# Capture current boot
tracelens capture --boot current

# Capture previous boot (after a crash/reboot)
tracelens capture --boot previous
```

## Filtered Capture

```bash
# Capture specific service(s)
tracelens capture --unit docker.service
tracelens capture --unit nginx.service --unit postgresql.service

# Capture by priority (errors and above)
tracelens capture --priority err
```

## What Gets Collected

| Source | Collector | Data |
|--------|-----------|------|
| `journalctl` | Journal | Structured log entries with timestamps, units, priorities |
| `dmesg` | Kernel | Kernel ring buffer with OOM, hardware, and driver events |
| `systemctl` | Units | Service states, failed units, unit properties |
| `ps` | Processes | Running processes with CPU/memory usage |
| `/proc/meminfo` + `df` | Resources | Memory usage, swap, disk usage per filesystem |
| `journalctl --list-boots` | Boot | Boot session history, uptime, system identity |
| Package manager logs | Packages | Recent installs, updates, removals |

## Case Structure

Each capture creates a timestamped directory:

```
~/.local/share/tracelens/cases/20260315_143022/
├── metadata.json          # Case info: timestamp, hostname, distro
├── journal_events.json    # Collected journal entries
├── kernel_events.json     # dmesg output
├── service_units.json     # systemd unit states
├── processes.json         # Process listing
├── resources.json         # Memory/disk snapshot
├── boot_sessions.json     # Boot history
└── package_changes.json   # Recent package changes
```

## Listing Cases

```bash
tracelens list
```

Shows all captured cases with timestamps and summary info.

## Data Storage

- Default location: `~/.local/share/tracelens/`
- Override with: `TRACELENS_DATA_DIR=/path/to/dir`
- All data stays local — nothing is uploaded
