# Pattern Detectors

TraceLens includes 8 built-in pattern detectors that analyze captured evidence offline. No network access or AI required.

## 1. Service Restart Loops

**Detects**: systemd services that restarted multiple times in a short period.

**How it works**: Groups service status-change events by unit name and checks for rapid state transitions (active → failed → active).

**Threshold**: 3+ restarts within 15 minutes.

**Example finding**:
```
⚠ Service restart loop: docker.service
  Restarted 4 times in 15 minutes
  → Check: journalctl -u docker.service --since "1 hour ago"
  → Check: systemctl status docker.service
```

## 2. OOM Kills

**Detects**: Out-of-memory killer events in kernel logs.

**How it works**: Scans `dmesg` output for OOM killer patterns (`Killed process`, `Out of memory`, `oom-kill`).

**Example finding**:
```
🔴 OOM kill detected
  Process mysql killed by OOM killer
  → Check: journalctl -k --grep="oom" --since "1 hour ago"
  → Check: free -h
```

## 3. Disk Pressure

**Detects**: Filesystems nearing capacity.

**Thresholds**:
- Warning: >85% usage
- Critical: >95% usage

**Example finding**:
```
⚠ Near-full filesystem: /var (91% used)
  66GB of 72GB used
  → Check: df -h /var
  → Check: du -sh /var/log/*
```

## 4. Memory Pressure

**Detects**: Low available memory relative to total.

**Thresholds**:
- Warning: available < 15% of total
- Critical: available < 5% of total AND swap in use

**Example finding**:
```
⚠ Memory pressure: 720MB available of 16GB (4.4%)
  Swap usage: 2.1GB
  → Check: free -h
  → Check: ps aux --sort=-%mem | head -20
```

## 5. Kernel Warnings

**Detects**: Recurring kernel warnings and errors.

**How it works**: Clusters kernel messages by first 5 words of the message text. Flags clusters with 3+ occurrences as patterns.

**Covers**: Hardware errors, driver issues, filesystem warnings, ACPI errors.

**Example finding**:
```
⚠ Recurring kernel warning (12 occurrences)
  "nouveau 0000:01:00.0: fifo: channel timeout"
  → Check: dmesg --level=warn,err
```

## 6. High CPU Load

**Detects**: System load average significantly exceeding CPU core count.

**Thresholds**:
- Warning: load > 2× CPU count
- Critical: load > 4× CPU count

**Example finding**:
```
⚠ High system load: 24.5 (4 cores)
  Load is 6.1× CPU count
  → Check: top -bn1 | head -20
  → Check: ps aux --sort=-%cpu | head -20
```

## 7. Authentication Failures

**Detects**: Clusters of failed login attempts (potential brute force).

**How it works**: Searches journal events for `authentication failure`, `Failed password`, and `Invalid user` patterns from sshd and PAM.

**Threshold**: 10+ failures within the capture window.

**Example finding**:
```
⚠ Authentication failure cluster: 47 failures
  Possible brute-force attempt
  → Check: journalctl -t sshd --grep="Failed" --since "1 hour ago"
  → Check: last -f /var/log/btmp | head -20
```

## 8. Error Bursts

**Detects**: Sudden spikes in error-priority log messages.

**How it works**: Buckets error-level journal events into 5-minute windows and compares each bucket to the rolling average. Flags windows with 3× the average error rate.

**Example finding**:
```
⚠ Error burst at 14:32 — 85 errors in 5 minutes
  Normal rate: ~12 errors per 5 minutes
  → Check: journalctl -p err --since "14:30" --until "14:40"
```

## Severity Classification

| Level | Meaning |
|-------|---------|
| `CRITICAL` | Immediate action needed (OOM kills, >95% disk, >4× load) |
| `WARNING` | Should investigate soon (restart loops, 85%+ disk, errors) |
| `INFO` | Informational findings (minor patterns, recommendations) |

## Adding Custom Detectors

See the [[Adding a Pattern Detector]] guide for contributing new detection rules.
