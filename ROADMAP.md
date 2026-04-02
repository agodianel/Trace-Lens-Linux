# TraceLens Roadmap

## v0.1 — MVP (Current)
- [x] CLI: doctor, capture, diagnose, report, ui, diff, list, service
- [x] Collectors: journal, dmesg, systemd, processes, resources, boot, packages
- [x] Offline diagnosis engine with pattern detection
- [x] Reports: Markdown, HTML, JSON, plain text
- [x] Dashboard: Overview, Timeline, Services, Logs, Kernel, Reports, Diff, AI Insights
- [x] Optional systemd service mode
- [x] Optional AI provider abstraction (Anthropic)
- [x] macOS support: unified log, launchd, Homebrew/MacPorts, native storage paths
- [x] Cross-platform CI (Linux distro containers + macOS runner)

## v0.2 — Polish
- [ ] Richer boot analysis and comparison
- [ ] Package-update-to-failure correlation
- [ ] Dashboard auto-refresh
- [ ] Case retention/cleanup policies
- [ ] Config file creation wizard
- [ ] macOS launchd plist for background service mode
- [ ] Deeper macOS collectors (pmset, system_profiler, crash logs)

## v0.3 — Packaging
- [ ] AUR package
- [ ] uv tool stable release
- [ ] Man pages
- [ ] Shell completions (bash, zsh, fish)

## v0.4 — Extended AI
- [ ] OpenAI-compatible provider
- [ ] Local model adapter (ollama)
- [ ] AI-generated report improvements
- [ ] Incident clustering

## Future
- [ ] Prometheus metrics export
- [ ] Webhook/notification support
- [ ] Multi-host comparison
- [ ] Container/Podman awareness
