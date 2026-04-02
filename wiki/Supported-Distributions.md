# Supported Platforms

TraceLens runs on Linux and macOS. It automatically detects the operating system, init system, and package manager at runtime.

---

## macOS

TraceLens detects macOS automatically via `platform.system()` and uses native tools:

| Feature | Tool | Notes |
|---------|------|-------|
| Log collection | `log show` (Unified Log) | Priority filtering supported |
| Service discovery | `launchctl list` | Shows active, inactive, and failed services |
| Service logs | `log show --predicate` | Per-service log filtering |
| Kernel messages | `dmesg` | Plain output (no GNU flags) |
| Boot session | `sysctl kern.boottime` | Single-boot history |
| Memory/swap | `sysctl` + `vm_stat` | Full memory and swap reporting |
| Load average | `os.getloadavg()` | Cross-platform |
| Filesystems | `df -kP` | POSIX-portable output |
| Package history | `brew list --versions` | Homebrew; MacPorts via `port installed` |
| Storage path | `~/Library/Application Support/TraceLens` | macOS-native |
| Background service | — | Not yet supported (systemd-only) |

**Minimum version:** macOS 12 (Monterey) or later with Python 3.11+.

---

## Linux

### Fully Supported

These distributions have been tested and work with all TraceLens features:

| Distro | Versions | Init | Package Collector | Notes |
|--------|----------|------|-------------------|-------|
| **Arch Linux** | Rolling | systemd | pacman | Full support |
| **Ubuntu** | 22.04+ | systemd | apt | Full support |
| **Debian** | 12+ (Bookworm) | systemd | apt | Full support |
| **Fedora** | 38+ | systemd | dnf | Full support |
| **RHEL / CentOS Stream** | 9+ | systemd | dnf/yum | Full support |
| **openSUSE** | Tumbleweed, Leap 15.5+ | systemd | zypper (planned) | Core works, package collector pending |
| **Linux Mint** | 21+ | systemd | apt | Same as Ubuntu |
| **Pop!_OS** | 22.04+ | systemd | apt | Same as Ubuntu |
| **Manjaro** | Rolling | systemd | pacman | Same as Arch |
| **EndeavourOS** | Rolling | systemd | pacman | Same as Arch |

### Partial Support

These distributions work with most features but have limitations:

| Distro | Limitation | Workaround |
|--------|------------|------------|
| **Alpine Linux** | openRC (no systemd) | Journal/service collectors skip; process/resource/kernel collectors work |
| **Void Linux** | runit (no systemd) | Same as Alpine |
| **Gentoo** | OpenRC or systemd depending on profile | systemd profile: full support; OpenRC: partial |
| **NixOS** | Non-standard package management | Package collector won't show history; all other collectors work |
| **Slackware** | SysVinit, no systemd | Very limited collector support |

## Init System / Service Manager Impact

TraceLens features depend on the init system or service manager:

| Feature | systemd | launchd (macOS) | openRC | runit | sysvinit |
|---------|---------|-----------------|--------|-------|----------|
| Log collection | ✅ journalctl | ✅ log show | ❌ | ❌ | ❌ |
| Service status | ✅ systemctl | ✅ launchctl | ❌ | ❌ | ❌ |
| Boot history | ✅ | ✅ (current only) | ❌ | ❌ | ❌ |
| Kernel messages | ✅ | ✅ | ✅ | ✅ | ✅ |
| Process listing | ✅ | ✅ | ✅ | ✅ | ✅ |
| Resource usage | ✅ | ✅ | ✅ | ✅ | ✅ |
| Package history | ✅ | ✅ (brew/port) | ✅ | ✅ | ✅ |
| Diagnosis engine | ✅ | ✅ | Partial | Partial | Partial |
| Background service | ✅ | ❌ | ❌ | ❌ | ❌ |
| Dashboard | ✅ | ✅ | ✅ | ✅ | ✅ |

## Checking Compatibility

Run `tracelens doctor` to see what works on your system:

```bash
tracelens doctor
```

The doctor command checks for each tool's availability and reports what features are available vs missing.

## Contributing Distro Support

If TraceLens doesn't work on your distribution, please open an issue using the [Distro Compatibility template](https://github.com/yourusername/tracelens-linux/issues/new?template=distro_compatibility.md). Pull requests adding support for new init systems or package managers are welcome.
