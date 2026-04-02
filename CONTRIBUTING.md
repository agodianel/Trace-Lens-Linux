# Contributing to TraceLens Linux

## Development Setup

```bash
git clone https://github.com/agodianel/Trace-Lens-Linux.git
cd Trace-Lens-Linux
uv sync --extra dev
```

## Running Tests

```bash
uv run pytest
uv run pytest tests/unit/ -v
uv run pytest --cov=tracelens
```

## Code Style

```bash
uv run ruff check src/ tests/
uv run ruff format src/ tests/
```

## Project Structure

- `src/tracelens/` — main package
  - `collectors/` — system data collectors (journal, dmesg, systemd, etc.)
  - `diagnosis/` — pattern-based analysis engine
  - `reports/` — report generators (markdown, HTML, JSON, text)
  - `ui/` — Dash dashboard (overview, timeline, services, logs, kernel, reports, diff, terminal, AI insights)
  - `ai/` — optional AI provider integration
  - `schemas/` — Pydantic models for all data types
- `tests/` — unit and integration tests
- `docs/` — documentation
- `packaging/` — systemd templates, AUR

## Adding a Collector

1. Create `src/tracelens/collectors/your_collector.py`
2. Return Pydantic models from `schemas/events.py`
3. Wire into `capture.py` to include in case captures

## Adding a Diagnosis Pattern

1. Add detector function to `diagnosis/patterns.py`
2. Register in `diagnosis/rules.py`
3. Add tests in `tests/unit/test_patterns.py`

## Pull Requests

- Keep changes focused
- Include tests for new patterns/rules
- Update docs if adding CLI commands or dashboard pages
