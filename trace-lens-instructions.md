# TraceLens Linux — Full Build Spec

This document is a production-oriented specification you can give to Claude Code to build the repository.

The goal is to create a complete Linux diagnostics and incident understanding tool written primarily in Python. It should help users understand what is happening on their Linux system through terminal commands, local data capture, automated diagnosis, report generation, and a local browser dashboard.

The tool must be useful without requiring any AI API key. AI support is optional and additive, not required for the core product.

***

## Product mission

Build **TraceLens Linux**, a local-first Linux diagnostics platform that:

- collects system evidence from Linux in a structured way
- helps users understand failures, instability, slowness, restarts, crashes, and anomalies
- offers both terminal commands and a local web dashboard
- can run on demand or as an optional background systemd service
- can generate human-readable reports
- can work fully offline in Python without any API key
- can optionally use AI providers such as Claude or others if the user configures API keys

This must solve a real Linux pain point:

**Linux debugging is powerful but fragmented. Users jump between `journalctl`, `dmesg`, `systemctl`, process tools, notes, and guesses. TraceLens should unify that into one understandable workflow.**

***

## Core product promise

**Understand what your Linux system is doing, why it failed, and what changed — from one tool.**

Secondary framing:

- Capture incident evidence from Linux.
- Diagnose likely causes.
- Visualize system behavior in a browser dashboard.
- Export reports for humans, teams, and future debugging.

***

## Non-negotiable constraints

1. The project must be built primarily in Python.
2. The core product must work without any cloud dependency.
3. AI features must be optional.
4. The local dashboard must work without requiring an external hosted service.
5. The tool must support terminal-first users.
6. The tool must support an optional systemd service mode.
7. The tool must produce understandable outputs, not just raw data dumps.
8. The first version must be practical, not overengineered.

***

## Main user personas

### 1. Linux desktop power user
Wants to understand crashes, freezes, slow boots, driver issues, service failures, package-change regressions, and resource spikes.

### 2. Linux developer
Wants to diagnose environment issues, daemon failures, local service problems, dependency breakage, and machine drift.

### 3. Homelab / self-hosting user
Wants visibility into reboots, service restarts, storage issues, network incidents, and recurring faults.

### 4. Support / operations engineer
Wants a structured incident bundle and readable report instead of asking users to paste random logs.

***

## Product modes

TraceLens should have three operating modes.

### Mode A — On-demand CLI
The user runs commands manually when they need diagnosis or evidence capture.

Examples:

- `tracelens diagnose`
- `tracelens capture`
- `tracelens report`
- `tracelens ui`
- `tracelens doctor`
- `tracelens diff case-a case-b`

### Mode B — Local dashboard
The user runs a local web app that opens in the browser and lets them inspect system state, incidents, logs, timelines, services, and generated reports.

Examples:

- `tracelens ui`
- `tracelens ui --open`
- `tracelens dashboard`

### Mode C — Background monitoring service
The user optionally enables TraceLens as a systemd service so it can continuously collect metadata, detect incidents, and keep rolling local history.

Examples:

- `sudo systemctl enable --now tracelens.service`
- `systemctl --user enable --now tracelens.service`

This background mode must be optional.

***

## High-level feature set

### Core features

- local evidence collection
- system diagnostics
- incident timeline generation
- service failure analysis
- boot analysis
- log exploration
- report generation
- diffing between two captured incidents
- browser dashboard
- terminal workflow
- optional background monitoring

### Optional AI features

- summarize incidents in plain English
- propose likely root-cause zones
- suggest next diagnostic steps
- classify incidents by type
- generate improved report drafts

### Important principle

AI must never be required for:

- data capture
- parsing
- diagnosis pipeline execution
- evidence storage
- report creation
- dashboard usage

The offline Python path must always exist.

***

## Real Linux problem being solved

Linux has excellent primitives, but poor coherence for normal diagnosis.

Users often have to combine:

- `journalctl`
- `dmesg`
- `systemctl`
- `ps`, `top`, or `htop`
- package manager history
- boot analysis
- service restart history
- disk / memory / network snapshots

TraceLens should create a unified layer that turns these separate sources into:

- one incident case
- one timeline
- one report
- one dashboard
- one workflow

***

## Core architecture

The architecture must be modular.

### 1. Collectors
Collectors gather raw evidence from the OS.

Examples:

- journald collector
- dmesg collector
- systemd unit status collector
- process snapshot collector
- memory and disk snapshot collector
- network summary collector
- package history collector where feasible
- boot metadata collector

### 2. Normalizers
Normalize each source into stable internal schemas.

Examples:

- normalized log event
- normalized kernel event
- normalized service event
- normalized resource sample
- normalized package change event

### 3. Incident engine
The engine groups related evidence into one incident or diagnosis case.

Responsibilities:

- detect time windows of interest
- correlate failures with resource spikes or restarts
- assign severity
- tag impacted services or subsystems
- build summary objects

### 4. Report engine
Generates outputs such as:

- markdown report
- JSON report
- HTML report
- plain text terminal summary

### 5. Dashboard layer
Local Dash app that visualizes:

- overview
- logs
- services
- timeline
- kernel events
- reports
- diffs

### 6. Optional AI layer
An adapter-based system for optional summarization.

Providers:

- none (default)
- Anthropic / Claude
- OpenAI-compatible provider
- local model adapters later if feasible

***

## Technical stack

Use Python first.

### Required stack

- Python 3.11+
- Typer or Click for CLI, Typer preferred
- Dash for dashboard UI
- Plotly for charts and interactive graphs
- Pydantic for schemas
- Rich for terminal formatting
- SQLite for local metadata/index if needed
- systemd journal integration through subprocess first, direct bindings optional later
- `webbrowser` module to open dashboard automatically

### Keep dependencies reasonable
Do not turn this into a dependency-heavy observability platform in v1.

***

## Data sources for v1

Implement these first.

### journald
Collect logs using `journalctl`, with support for:

- current boot
- previous boot
- time range
- priority filter
- unit filter
- JSON output parsing where possible

### kernel logs
Collect `dmesg` output and normalize kernel warnings, hardware messages, driver issues, OOM indicators, and fatal errors.

### systemd units
Collect:

- failed units
- restart counts when derivable
- active state
- substate
- recent service events
- unit descriptions

### boot metadata
Collect boot sessions and allow comparisons between boots.

### process/system snapshot
Collect a lightweight snapshot of:

- top CPU consumers
- top memory consumers
- system load
- memory pressure indicators if accessible
- disk usage summary

### package/update history
Add this as optional and distro-aware. Start with Arch support if practical.

***

## Core commands

The CLI should feel polished and serious.

### `tracelens doctor`
Quick health check of environment and permissions.

Responsibilities:

- check Python environment health
- check if `journalctl` is accessible
- check if `systemctl` is present
- check dashboard dependencies
- check write permissions for local data directory
- check whether service mode is enabled
- show optional AI provider configuration status

### `tracelens capture`
Create a structured local case from current system evidence.

Examples:

- `tracelens capture`
- `tracelens capture --since "1 hour ago"`
- `tracelens capture --boot current`
- `tracelens capture --unit docker.service`
- `tracelens capture --tag slow-boot`

Output:

- creates a case folder
- stores normalized artifacts
- prints summary path

### `tracelens diagnose`
Analyze the current system or a captured case.

Examples:

- `tracelens diagnose`
- `tracelens diagnose latest`
- `tracelens diagnose case-2026-04-02-001`
- `tracelens diagnose --boot previous`

Output:

- terminal summary
- severity estimate
- likely impacted areas
- likely patterns such as restart loop, OOM, boot failure, dependency issue, noisy service, repeated kernel warning

### `tracelens report`
Generate a readable report.

Examples:

- `tracelens report latest`
- `tracelens report latest --format md`
- `tracelens report latest --format html`
- `tracelens report latest --format json`

### `tracelens ui`
Launch the local dashboard.

Examples:

- `tracelens ui`
- `tracelens ui --open`
- `tracelens ui --port 8765`
- `tracelens ui latest`

Responsibilities:

- start local Dash server
- optionally open browser automatically
- show current system and past cases

### `tracelens diff`
Compare two cases or boots.

Examples:

- `tracelens diff case-a case-b`
- `tracelens diff --boot previous --boot current`

### `tracelens service`
Manage the optional background service.

Examples:

- `tracelens service install`
- `tracelens service enable`
- `tracelens service disable`
- `tracelens service status`
- `tracelens service logs`

This command should help users manage systemd integration without manual friction.

***

## Dashboard requirements

The dashboard is a major part of the product.

It should be local, clean, understandable, and useful without AI.

### Main dashboard pages

#### 1. Overview
Show:

- machine identity
- recent incidents
- current health summary
- number of failed services
- top warnings/errors in recent time window
- quick links to recent cases

#### 2. Timeline
Show correlated events on a time axis:

- journal events
- kernel events
- service restarts
- resource spikes
- boot boundaries
- package changes if available

#### 3. Services
Show systemd service-oriented analysis:

- failed units
- flapping/restarting units
- degraded services
- dependencies if practical
- recent unit-specific logs

#### 4. Logs Explorer
Provide filters for:

- time range
- unit
- priority
- boot id
- keyword search
- subsystem tag if derived

#### 5. Kernel / Hardware
Show:

- kernel warnings
- driver issues
- USB or device attach/detach anomalies
- OOM or fatal patterns
- hardware-related event clusters

#### 6. Reports
List generated reports and allow exporting or viewing them.

#### 7. Diff View
Compare:

- two incidents
- two boots
- current system vs previous snapshot

#### 8. AI Insights (optional)
Show:

- incident summary
- likely root-cause zones
- next suggested commands
- caveat that AI output is advisory only

***

## Systemd integration

This is one of the most important differentiators.

TraceLens should optionally support running as a long-lived Linux service.

### Service goals

- keep lightweight rolling evidence
- periodically collect summaries
- detect incident-worthy events
- make past state available for comparison
- remain low overhead

### Service modes

#### System service
For machine-wide diagnostics.

Expected unit file example name:

- `tracelens.service`

#### User service
For per-user diagnostics without full system privileges where feasible.

Expected unit file example name:

- `tracelens.service` under user systemd

### Installation support
The project should provide commands or helper functions to install unit files.

Examples:

- install system service template
- install user service template
- print instructions if root is required

### What the service should do

At a minimum:

- collect rolling metadata periodically
- detect recent failures and create/update cases
- store summaries in local data directory
- expose collected history to the dashboard

### What the service must not do

- consume excessive resources
- send data remotely by default
- require AI API keys
- break systems with aggressive polling

***

## Offline-first diagnosis engine

This is critical.

The tool must generate useful diagnosis without any external LLM.

Build a rules-and-pattern engine in Python first.

### Offline diagnosis examples

Detect patterns such as:

- repeated service restart loops
- unit entered failed state
- OOM-related instability
- boot slowdown indicators
- kernel warning bursts
- package update followed by service degradation
- repeated authentication failures
- disk full or near-full risks
- network service instability

### Output style

For each diagnosis result, generate:

- concise summary
- evidence list
- affected components
- confidence or strength estimate
- recommended next commands
- recommendation to inspect in dashboard if helpful

This makes the tool useful even with zero AI.

***

## Optional AI integration

AI should enhance understanding, not create dependency.

### Requirements

- AI disabled by default
- API keys optional
- provider selection through config
- explicit disclaimer that AI insights are advisory

### Example providers

- Claude / Anthropic API
- OpenAI-compatible endpoint
- future local model adapter

### Suggested AI tasks

- summarize large incidents
- rewrite technical evidence into a human-readable incident report
- suggest likely subsystems to inspect next
- suggest additional `tracelens` commands
- cluster similar incidents semantically

### Not allowed for AI

- modifying raw evidence
- deleting cases automatically
- replacing deterministic diagnosis
- claiming certainty without evidence

***

## Report generation

The tool should generate polished reports.

### Formats

- Markdown
- HTML
- JSON
- plain text summary

### Report contents

- case metadata
- incident summary
- time window
- failed services
- key errors and warnings
- kernel anomalies
- resource observations
- diagnosis findings
- optional AI note block
- suggested follow-up commands

### Main use cases

- attach to GitHub issue
- send to team
- archive for comparison
- use as support artifact

***

## Local data model

Store everything locally in a structured path.

Example:

```text
~/.local/share/tracelens/
  config/
    settings.toml
    providers.toml
  cases/
    2026-04-02_001/
      metadata.json
      journal.jsonl
      kernel.jsonl
      services.json
      system_snapshot.json
      findings.json
      report.md
      report.html
  cache/
  state/
  logs/
```

For system service mode, support a system path such as:

```text
/var/lib/tracelens/
```

***

## Config design

Use a clear config file.

Example settings:

- dashboard host and port
- default capture window
- storage path
- retention policy
- AI provider enabled/disabled
- API keys via environment variables, not plain text if possible
- service polling interval
- distro-specific features toggles

***

## Security and privacy

This tool inspects system logs and state, so privacy matters.

Requirements:

- local-first by default
- no telemetry by default
- no remote upload without explicit user action
- clearly mark what data AI providers may receive if user enables them
- redact or optionally mask sensitive fields in exported reports

***

## UX requirements

### Terminal UX

Use Rich for:

- colored severity levels
- compact tables
- status messages
- progress indicators
- readable diagnosis blocks

### Dashboard UX

Use Dash + Plotly for:

- timeline charts
- severity bars
- event distributions
- service health summaries
- filters and drill-downs

The dashboard should be understandable by someone who is technical but not a Linux expert.

***

## Packaging goals

Prepare the project to be installable through:

- pip / pipx
- Git clone and local run
- later AUR packaging for Arch Linux

This means:

- proper `pyproject.toml`
- CLI entry points
- manageable dependencies
- packaged systemd service templates

***

## Repository structure

```text
tracelens-linux/
├── README.md
├── LICENSE
├── ROADMAP.md
├── CONTRIBUTING.md
├── CLAUDE.md
├── AGENTS.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── .github/
│   ├── copilot-instructions.md
│   ├── workflows/
│   └── ISSUE_TEMPLATE/
├── docs/
│   ├── architecture.md
│   ├── dashboard.md
│   ├── service-mode.md
│   ├── report-format.md
│   └── offline-diagnosis.md
├── scripts/
│   ├── install_user_service.py
│   ├── install_system_service.py
│   └── open_dashboard.py
├── packaging/
│   ├── systemd/
│   │   ├── tracelens.service
│   │   └── tracelens-user.service
│   └── aur/
│       └── PKGBUILD.example
├── ui/
│   ├── app.py
│   ├── pages/
│   │   ├── overview.py
│   │   ├── timeline.py
│   │   ├── services.py
│   │   ├── logs.py
│   │   ├── kernel.py
│   │   ├── reports.py
│   │   ├── diff.py
│   │   └── ai_insights.py
│   └── assets/
├── src/
│   └── tracelens/
│       ├── cli.py
│       ├── config.py
│       ├── storage.py
│       ├── doctor.py
│       ├── capture.py
│       ├── diagnose.py
│       ├── report.py
│       ├── diff.py
│       ├── service.py
│       ├── dashboard.py
│       ├── ai/
│       │   ├── base.py
│       │   ├── anthropic_provider.py
│       │   └── disabled_provider.py
│       ├── collectors/
│       │   ├── journal.py
│       │   ├── dmesg.py
│       │   ├── systemd_units.py
│       │   ├── processes.py
│       │   ├── resources.py
│       │   ├── boot.py
│       │   └── packages.py
│       ├── diagnosis/
│       │   ├── engine.py
│       │   ├── rules.py
│       │   ├── patterns.py
│       │   └── severity.py
│       ├── reports/
│       │   ├── markdown.py
│       │   ├── html.py
│       │   ├── json_report.py
│       │   └── text.py
│       ├── schemas/
│       │   ├── case.py
│       │   ├── events.py
│       │   ├── findings.py
│       │   └── settings.py
│       └── utils/
│           ├── time.py
│           ├── redaction.py
│           ├── browser.py
│           └── subprocess.py
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── fixtures/
│   └── golden_reports/
└── examples/
    ├── sample_cases/
    └── screenshots/
```

***

## Suggested implementation phases

### Phase 1 — Foundation
Build:

- project skeleton
- schemas
- config system
- CLI shell
- storage system
- `doctor`, `capture`, `diagnose`, `report`

### Phase 2 — Core Linux collectors
Build:

- journald collector
- dmesg collector
- systemd units collector
- process/resource snapshots
- boot metadata

### Phase 3 — Offline diagnosis
Build:

- rules engine
- pattern detectors
- severity tagging
- terminal diagnosis output
- report generation

### Phase 4 — Dashboard
Build:

- Dash shell
- overview page
- timeline page
- services page
- logs page
- reports page
- browser auto-open support

### Phase 5 — Service mode
Build:

- service manager command
- unit templates
- rolling capture loop
- retention logic
- dashboard history integration

### Phase 6 — Optional AI
Build:

- provider abstraction
- disabled-by-default AI layer
- Claude provider adapter
- AI summary page and report block

### Phase 7 — Polish
Build:

- docs
- package metadata
- AUR readiness
- screenshots
- sample reports
- issue templates

***

## What success looks like

A user should be able to:

1. Install TraceLens.
2. Run `tracelens doctor` and confirm environment support.
3. Run `tracelens diagnose` and get a useful terminal diagnosis.
4. Run `tracelens ui` and see a local dashboard with meaningful pages.
5. Run `tracelens report latest --format md` and get a readable report.
6. Optionally enable `tracelens.service` to keep local history.
7. Optionally add an AI key later for richer summaries.

Even without any API key, the tool must already feel complete.

***

## Important anti-patterns to avoid

Do not build:

- a vague observability clone
- a cloud-first monitoring product
- an AI wrapper over shell commands
- a dashboard with no real diagnosis engine
- a tool that requires root for everything
- a tool that stores opaque blobs users cannot inspect
- a tool that becomes Arch-only too early

***

## Build instructions for Claude Code

Use this section as direct implementation guidance.

### Build goals

Build the repository as a serious open-source Linux diagnostics tool in Python.

### Priorities

1. Offline usefulness first.
2. CLI before AI.
3. Diagnosis before fancy visuals.
4. Dashboard as a strong companion, not empty chrome.
5. Service mode optional, clean, and low-overhead.
6. Architecture should support future AUR packaging.

### Implementation rules

- Use Python 3.11+.
- Use Typer for CLI.
- Use Dash + Plotly for UI.
- Use Pydantic for schemas.
- Use Rich for CLI presentation.
- Use subprocess-based collectors initially for reliability and portability.
- Keep collector interfaces clean so they can be replaced later.
- Store data in human-inspectable JSON / JSONL / Markdown where possible.
- Generate sample cases for development and tests.
- Add tests for collectors, diagnosis rules, and report output.
- Build one polished end-to-end workflow before expanding scope.

### First milestone to implement

Deliver a working MVP with:

- `tracelens doctor`
- `tracelens capture`
- `tracelens diagnose`
- `tracelens report`
- `tracelens ui`
- Dash pages: Overview, Timeline, Logs, Services
- local storage of cases
- offline rule-based diagnosis
- markdown and JSON reports

### Second milestone

Add:

- `tracelens diff`
- service mode helpers
- systemd unit templates
- HTML reports
- optional AI provider abstraction

### Third milestone

Add:

- optional AI provider support
- AI Insights dashboard page
- richer boot and package history correlation
- packaging polish

***

## Final positioning

TraceLens Linux should feel like this:

**A complete local Linux diagnostics tool that captures evidence, explains incidents, visualizes system behavior, and optionally runs as a systemd service — all with a Python-first architecture and no required AI key.**

That is the identity of the project.
