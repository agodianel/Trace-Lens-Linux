# TraceLens Wiki

Welcome to the TraceLens wiki — your complete guide to using and extending the local-first diagnostics platform for Linux and macOS.

## Getting Started

- [[Installation]] — Install with uv or from source (Linux & macOS)
- [[Quick Start]] — Your first capture and diagnosis in 60 seconds
- [[Doctor Command]] — Check your environment

## User Guide

- [[Capturing Evidence]] — How `tracelens capture` works
- [[Diagnosing Issues]] — Understanding the diagnosis engine
- [[Generating Reports]] — Output formats and sharing
- [[Comparing Cases]] — Using `tracelens diff`
- [[Dashboard]] — The browser-based UI
- [[Background Service]] — Continuous monitoring with systemd

## Diagnosis Reference

- [[Pattern Detectors]] — All 8 built-in detectors explained
- [[Severity Levels]] — How findings are classified
- [[Recommended Commands]] — What TraceLens suggests and why

## Configuration

- [[Environment Variables]] — All configuration options
- [[Redaction]] — Sanitizing sensitive data
- [[AI Provider Setup]] — Optional Claude/Anthropic integration

## Distro & Platform Compatibility

- [[Supported Platforms]] — Linux distros and macOS support matrix
- [[Non-systemd Systems]] — openRC, runit, s6 considerations
- [[Package Manager Support]] — Arch, Debian, Fedora, Homebrew, and more

## Development

- [[Architecture]] — How the codebase is organized
- [[Adding a Collector]] — Contribute new data sources
- [[Adding a Pattern Detector]] — Contribute new diagnosis rules
- [[Testing]] — Running and writing tests
