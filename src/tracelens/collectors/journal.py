"""Journal log collector using journalctl."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from tracelens.schemas.events import JournalEvent, Priority
from tracelens.utils.platform import supports_macos_unified_log, supports_systemd
from tracelens.utils.subprocess import run_cmd

_PRIORITY_MAP = {
    "0": Priority.EMERG,
    "1": Priority.ALERT,
    "2": Priority.CRIT,
    "3": Priority.ERR,
    "4": Priority.WARNING,
    "5": Priority.NOTICE,
    "6": Priority.INFO,
    "7": Priority.DEBUG,
}

_SYSLOG_LINE = re.compile(
    r"^(?P<timestamp>(?:[A-Z][a-z]{2}\s+\d+\s+\d{2}:\d{2}:\d{2})|"
    r"(?:\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[-+]\d{4})?))"
    r"\s+(?P<hostname>\S+)\s+(?P<rest>.*)$"
)

_PRIORITY_ALIASES = {
    "warn": Priority.WARNING,
    "warning": Priority.WARNING,
    "notice": Priority.NOTICE,
    "info": Priority.INFO,
    "debug": Priority.DEBUG,
    "err": Priority.ERR,
    "error": Priority.ERR,
    "crit": Priority.CRIT,
    "critical": Priority.CRIT,
    "alert": Priority.ALERT,
    "emerg": Priority.EMERG,
    "emergency": Priority.EMERG,
}

_PRIORITY_RANK = {
    Priority.EMERG: 0,
    Priority.ALERT: 1,
    Priority.CRIT: 2,
    Priority.ERR: 3,
    Priority.WARNING: 4,
    Priority.NOTICE: 5,
    Priority.INFO: 6,
    Priority.DEBUG: 7,
}


def collect_journal(
    since: datetime | None = None,
    until: datetime | None = None,
    boot: str | None = None,
    unit: str | None = None,
    priority: str | None = None,
    max_lines: int = 5000,
) -> list[JournalEvent]:
    if supports_macos_unified_log():
        return _collect_macos_unified_log(
            since=since,
            until=until,
            unit=unit,
            priority=priority,
            max_lines=max_lines,
        )

    if not supports_systemd():
        return _collect_syslog_fallback(max_lines=max_lines)

    args = ["journalctl", "--output=json", "--no-pager", f"--lines={max_lines}"]

    if boot is not None:
        if boot == "current":
            args.append("-b")
            args.append("0")
        elif boot == "previous":
            args.append("-b")
            args.append("-1")
        else:
            args.append(f"-b={boot}")

    if since:
        args.append(f"--since={since.strftime('%Y-%m-%d %H:%M:%S')}")
    if until:
        args.append(f"--until={until.strftime('%Y-%m-%d %H:%M:%S')}")
    if unit:
        args.append(f"-u={unit}")
    if priority:
        args.append(f"-p={priority}")

    result = run_cmd(args, timeout=60)
    if result.returncode != 0:
        return []

    events = []
    for line in result.stdout.strip().splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue

        ts_raw = entry.get("__REALTIME_TIMESTAMP")
        if ts_raw:
            try:
                ts = datetime.fromtimestamp(int(ts_raw) / 1_000_000)
            except (ValueError, OSError):
                ts = datetime.now()
        else:
            ts = datetime.now()

        pri_str = str(entry.get("PRIORITY", "6"))
        pri = _PRIORITY_MAP.get(pri_str, Priority.INFO)

        events.append(
            JournalEvent(
                timestamp=ts,
                priority=pri,
                unit=entry.get("_SYSTEMD_UNIT", ""),
                message=entry.get("MESSAGE", ""),
                boot_id=entry.get("_BOOT_ID", ""),
                pid=int(entry["_PID"]) if "_PID" in entry else None,
                hostname=entry.get("_HOSTNAME", ""),
                syslog_identifier=entry.get("SYSLOG_IDENTIFIER", ""),
            )
        )

    return events


def collect_recent_errors(hours: int = 1) -> list[JournalEvent]:
    since = datetime.now().replace(microsecond=0)
    from datetime import timedelta

    since = since - timedelta(hours=hours)
    return collect_journal(since=since, priority="err")


def _collect_syslog_fallback(max_lines: int) -> list[JournalEvent]:
    for log_path in (Path("/var/log/syslog"), Path("/var/log/messages")):
        if not log_path.exists():
            continue
        try:
            lines = log_path.read_text(errors="replace").splitlines()[-max_lines:]
        except OSError:
            return []

        return _parse_syslog_lines(lines)

    return []


def _collect_macos_unified_log(
    since: datetime | None,
    until: datetime | None,
    unit: str | None,
    priority: str | None,
    max_lines: int,
) -> list[JournalEvent]:
    args = ["log", "show", "--style", "syslog"]
    if since:
        args.extend(["--start", since.strftime("%Y-%m-%d %H:%M:%S")])
    if until:
        args.extend(["--end", until.strftime("%Y-%m-%d %H:%M:%S")])
    if not since and not until:
        args.extend(["--last", "1h"])

    result = run_cmd(args, timeout=60)
    if result.returncode != 0:
        return []

    events = _parse_syslog_lines(result.stdout.splitlines()[-max_lines:])
    if unit:
        unit_lower = unit.lower()
        events = [
            event
            for event in events
            if unit_lower in event.syslog_identifier.lower() or unit_lower in event.message.lower()
        ]
    if priority:
        events = [event for event in events if _matches_priority_filter(event.priority, priority)]
    return events


def _parse_syslog_lines(lines: list[str]) -> list[JournalEvent]:
    events: list[JournalEvent] = []
    current_year = datetime.now().year
    for line in lines:
        event = _parse_syslog_line(line, current_year)
        if event is not None:
            events.append(event)
    return events


def _parse_syslog_line(line: str, current_year: int) -> JournalEvent | None:
    if not line.strip():
        return None

    match = _SYSLOG_LINE.match(line)
    if not match:
        return None

    timestamp = _parse_syslog_timestamp(match.group("timestamp"), current_year)
    hostname = match.group("hostname")
    rest = match.group("rest")
    prefix, _, message = rest.partition(":")
    if not message:
        message = rest
        prefix = ""

    identifier = prefix.split("[", 1)[0].strip()
    message = message.strip()
    priority = _priority_from_tag(message) or _infer_priority(message)
    message = re.sub(r"^<[^>]+>\s*", "", message)

    return JournalEvent(
        timestamp=timestamp,
        priority=priority,
        hostname=hostname,
        message=message,
        syslog_identifier=identifier,
    )


def _parse_syslog_timestamp(value: str, year: int) -> datetime:
    for fmt in ("%Y-%m-%d %H:%M:%S.%f%z", "%Y-%m-%d %H:%M:%S%z", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    try:
        return datetime.strptime(f"{year} {value}", "%Y %b %d %H:%M:%S")
    except ValueError:
        return datetime.now()


def _infer_priority(message: str) -> Priority:
    lowered = message.lower()
    if any(token in lowered for token in ("panic", "fatal", "critical")):
        return Priority.CRIT
    if any(token in lowered for token in ("error", "failed", "failure")):
        return Priority.ERR
    if any(token in lowered for token in ("warn", "deprecated", "timeout")):
        return Priority.WARNING
    return Priority.INFO


def _priority_from_tag(message: str) -> Priority | None:
    match = re.match(r"^<([^>]+)>", message)
    if not match:
        return None
    return _PRIORITY_ALIASES.get(match.group(1).strip().lower())


def _matches_priority_filter(priority: Priority, requested: str) -> bool:
    requested_priority = _PRIORITY_ALIASES.get(requested.lower())
    if requested_priority is None:
        return True
    return _PRIORITY_RANK[priority] <= _PRIORITY_RANK[requested_priority]
