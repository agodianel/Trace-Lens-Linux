# Architecture

TraceLens Linux follows a modular pipeline architecture:

```
Collectors → Normalizers (Pydantic) → Diagnosis Engine → Reports / Dashboard
```

## Collectors

Each collector wraps a Linux subsystem and produces Pydantic models:

- **journal.py** — `journalctl` JSON output → `JournalEvent`
- **dmesg.py** — `dmesg` output → `KernelEvent`
- **systemd_units.py** — `systemctl` → `ServiceUnit`
- **processes.py** — `ps` → `ProcessInfo`
- **resources.py** — `/proc/meminfo`, `df` → `ResourceSnapshot`
- **boot.py** — `journalctl --list-boots` → `BootSession`
- **packages.py** — pacman/apt/dnf logs → `PackageChange`

## Schemas

All data flows through Pydantic v2 models in `src/tracelens/schemas/`:

- `events.py` — normalized event types
- `case.py` — capture case metadata
- `findings.py` — diagnosis results
- `settings.py` — configuration

## Diagnosis Engine

Pattern-based, fully offline:

1. Rules in `diagnosis/rules.py` orchestrate all pattern detectors
2. Pattern detectors in `diagnosis/patterns.py` examine evidence
3. Each detector returns `Finding` objects with severity and confidence
4. Engine computes overall severity and summary

## Storage

Cases stored as human-inspectable files:

```
~/.local/share/tracelens/cases/<case-id>/
  metadata.json
  journal.jsonl
  kernel.jsonl
  services.json
  system_snapshot.json
  findings.json
  report.md
```

## Dashboard

Dash + Plotly app with callback-based pages. Each page module exposes `layout()` and `register_callbacks(app)`.

## AI Layer

Optional adapter pattern:
- `AIProvider` abstract base
- `DisabledProvider` — default noop
- `AnthropicProvider` — Claude API integration
