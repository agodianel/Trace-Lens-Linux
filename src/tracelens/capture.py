"""TraceLens capture — structured evidence collection."""

from __future__ import annotations

from datetime import datetime

from rich.console import Console

from tracelens.collectors.boot import get_current_boot_id, get_distro, get_hostname, get_kernel_version
from tracelens.collectors.dmesg import collect_dmesg
from tracelens.collectors.journal import collect_journal
from tracelens.collectors.packages import collect_package_history
from tracelens.collectors.processes import collect_top_processes
from tracelens.collectors.resources import collect_resources
from tracelens.collectors.systemd_units import collect_failed_units, collect_units
from tracelens.schemas.case import CaseMetadata
from tracelens.storage import (
    create_case_dir,
    generate_case_id,
    save_journal_events,
    save_kernel_events,
    save_metadata,
    save_services,
    save_system_snapshot,
)
from tracelens.utils.time import parse_since

console = Console()


def run_capture(
    since: str | None = None,
    boot: str | None = None,
    unit: str | None = None,
    tag: str | None = None,
) -> str:
    console.print("[blue]Capturing system evidence...[/blue]")

    case_id = generate_case_id(tag=tag)
    case_dir = create_case_dir(case_id)

    since_dt = parse_since(since) if since else None
    now = datetime.now()

    # System identity
    hostname = get_hostname()
    kernel = get_kernel_version()
    boot_id = get_current_boot_id()
    distro = get_distro()

    # Metadata
    metadata = CaseMetadata(
        case_id=case_id,
        created_at=now,
        hostname=hostname,
        kernel=kernel,
        boot_id=boot_id,
        capture_window_start=since_dt,
        capture_window_end=now,
        tags=[tag] if tag else [],
        unit_filter=unit,
        boot_filter=boot,
        distro=distro,
    )
    save_metadata(case_dir, metadata)

    # Journal
    with console.status("Collecting journal logs..."):
        journal_events = collect_journal(since=since_dt, boot=boot, unit=unit)
        save_journal_events(case_dir, journal_events)
    console.print(f"  [dim]Journal: {len(journal_events)} events[/dim]")

    # Kernel
    with console.status("Collecting kernel messages..."):
        kernel_events = collect_dmesg()
        save_kernel_events(case_dir, kernel_events)
    console.print(f"  [dim]Kernel: {len(kernel_events)} events[/dim]")

    # Services
    with console.status("Collecting service states..."):
        services = collect_units()
        failed = collect_failed_units()
        # Merge failed
        failed_names = {f.name for f in failed}
        for f in failed:
            if f.name not in {s.name for s in services}:
                services.append(f)
        save_services(case_dir, services)
    n_failed = sum(1 for s in services if s.active_state == "failed")
    console.print(f"  [dim]Services: {len(services)} units ({n_failed} failed)[/dim]")

    # System snapshot
    with console.status("Collecting system snapshot..."):
        resources = collect_resources()
        top_cpu = collect_top_processes(sort_by="cpu", count=15)
        top_mem = collect_top_processes(sort_by="mem", count=15)
        packages = collect_package_history(limit=50)

        snapshot = {
            "resources": resources.model_dump(mode="json"),
            "top_cpu": [p.model_dump(mode="json") for p in top_cpu],
            "top_mem": [p.model_dump(mode="json") for p in top_mem],
            "packages": [p.model_dump(mode="json") for p in packages],
        }
        save_system_snapshot(case_dir, snapshot)
    console.print(f"  [dim]Resources: {len(resources.filesystems)} filesystems, {len(packages)} package changes[/dim]")

    console.print(f"\n[green bold]Case captured:[/green bold] {case_id}")
    console.print(f"[dim]{case_dir}[/dim]")

    return case_id
