# Report Format

TraceLens generates reports in four formats.

## Markdown (`--format md`)

Structured Markdown with:
- Case metadata header
- Overall severity badge
- Numbered findings with evidence, affected components, and suggested commands
- System snapshot summary with filesystem table and top processes
- Optional AI insights block

Ideal for: GitHub issues, team documentation, archival.

## HTML (`--format html`)

Styled standalone HTML page with:
- Color-coded severity badges
- Finding cards with border highlights
- Code blocks for suggested commands
- Responsive layout

Ideal for: sharing via email, opening in browser, attaching to tickets.

## JSON (`--format json`)

Machine-readable JSON with:
- Full case metadata
- All findings with severity, confidence, pattern, evidence
- System snapshot data
- AI summary if available

Ideal for: automation, integration with other tools, programmatic analysis.

## Plain Text (`--format text`)

Compact terminal-friendly output with:
- ASCII-bordered sections
- Severity markers: [CRIT], [WARN], [INFO], [ OK ]
- Indented evidence and commands

Ideal for: piping to other commands, minimal environments, pasting in chat.

## Generation

```bash
tracelens report latest --format md
tracelens report latest --format html
tracelens report latest --format json
tracelens report latest --format text
```

Reports are saved to the case directory alongside captured evidence.
