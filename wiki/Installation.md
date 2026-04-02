# Installation

## Prerequisites

- **Linux** (any distribution with Python 3.11+) or **macOS** 12+ (Monterey or later)
- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/) (recommended)

## Install with uv (Recommended)

```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install TraceLens
uv tool install tracelens
```

This installs `tracelens` as an isolated tool available system-wide.

## Install from Source

```bash
git clone https://github.com/yourusername/tracelens-linux.git
cd tracelens-linux
uv sync
```

## Install from AUR (Arch Linux)

```bash
# With an AUR helper
yay -S tracelens
# Or manually
git clone https://aur.archlinux.org/tracelens.git
cd tracelens && makepkg -si
```

## Verify Installation

```bash
tracelens doctor
```

This checks that your system tools are accessible and that the data directory is writable. On Linux it looks for `journalctl`, `systemctl`, and `dmesg`; on macOS it checks for `log`, `launchctl`, and `dmesg`.

## Optional: AI Provider

TraceLens works fully offline. To enable AI-powered analysis:

```bash
# Install with AI dependencies
uv tool install "tracelens[ai]"

# Set your API key
export TRACELENS_AI_PROVIDER=anthropic
export ANTHROPIC_API_KEY=sk-ant-...
```

## Permissions

TraceLens runs as your user — it does **not** need root.

### Linux

For full log access:

```bash
# Add your user to the systemd-journal group (most distros)
sudo usermod -aG systemd-journal $USER

# Add to adm group for /var/log access (Debian/Ubuntu)
sudo usermod -aG adm $USER
```

Log out and back in for group changes to take effect.

### macOS

No extra permissions are needed in most cases. The macOS unified log (`log show`) exposes user-level messages by default. System-level or private log categories may require running TraceLens with `sudo`, but this is rarely needed for diagnostics.
