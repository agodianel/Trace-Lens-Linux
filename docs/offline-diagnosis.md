# Offline Diagnosis

TraceLens generates useful diagnosis without any external API. The diagnosis engine runs entirely in Python using deterministic pattern matching.

## How it works

1. Collectors gather evidence from system subsystems
2. Evidence is normalized into Pydantic models
3. Pattern detectors analyze the evidence
4. Findings are generated with severity, confidence, and recommendations

## Detected Patterns

### Service Restart Loops (`restart-loop`)
Detects when a systemd unit restarts 3+ times within 30 minutes. Correlates with journal start/restart events.

### Failed Services (`service-failed`)
Flags any systemd unit currently in failed state.

### OOM Killer (`oom-kill`)
Detects kernel Out-of-Memory killer invocations from dmesg. Extracts killed process names.

### Disk Pressure (`disk-full`, `disk-pressure`)
- Critical: filesystem ≥95% full
- Warning: filesystem ≥85% full

### Memory Pressure (`memory-pressure`)
- Critical: memory usage ≥95%
- Warning: memory usage ≥85%

### Swap Pressure (`swap-pressure`)
Warning when swap usage exceeds 80%.

### High System Load (`high-load`)
Warning when 1-minute load average exceeds 2× CPU count.

### Kernel Warning Bursts (`kernel-warning-burst`)
Clusters repeated kernel warnings/errors by message signature. Reports patterns with 3+ occurrences.

### Authentication Failures (`auth-failures`)
Detects 5+ authentication failures (failed passwords, invalid users) from journal events.

### Error Bursts (`error-burst`)
Detects 50+ error-priority events concentrated within a 5-minute window.

## Adding Custom Rules

Pattern detectors follow a simple interface:

```python
def detect_my_pattern(
    journal_events: list[JournalEvent],
    kernel_events: list[KernelEvent],
    services: list[ServiceUnit],
    resources: ResourceSnapshot | None,
) -> list[Finding]:
    # Analyze evidence
    # Return Finding objects
    ...
```

Add new detectors to `diagnosis/patterns.py` and register them in `diagnosis/rules.py`.
