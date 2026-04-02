# Support

## Getting Help

If you need help using TraceLens:

1. Read the README and the docs in `docs/`
2. Check the wiki pages in `wiki/`
3. Run `tracelens doctor` to verify your environment
4. Search existing GitHub issues before opening a new one

## Where to Ask

- **Bug reports**: GitHub Issues using the bug report template
- **Distro support problems**: GitHub Issues using the distro compatibility template
- **Security issues**: Follow the process in `SECURITY.md` and do not file public issues
- **General questions**: GitHub Discussions (recommended) or a regular issue if Discussions are not enabled yet

## What to Include

When asking for help, include:

- Your operating system and version
- Your service manager (`systemd`, `launchd`, `openRC`, `runit`, etc.)
- Your Python version
- Your TraceLens version
- Output from `tracelens doctor`
- Relevant command output or logs
- Whether you installed with `uv tool install`, `uv sync`, AUR, or another method

## Response Expectations

This is an early-stage project. Best-effort support only.

- Critical bugs: triaged as soon as practical
- General bug reports: reviewed when maintainers are available
- Feature requests: evaluated against roadmap fit and maintenance cost

## Before Sharing Logs

TraceLens is designed for diagnostics, which means your data may contain:

- Hostnames
- Usernames
- IP addresses
- Service names
- Application-specific log content

Use redaction features and review reports before posting them publicly.
