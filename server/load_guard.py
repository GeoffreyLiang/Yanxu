"""R01/R02. One admission snapshot shared by the entire service."""

import os
from pathlib import Path
import subprocess
import time

MIB = 1 << 20


def linux():
    counters = list(
        map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9])
    )
    mem = {
        r.split(":")[0]: int(r.split()[1]) * 1024
        for r in Path("/proc/meminfo").read_text().splitlines()
    }
    return dict(
        total=sum(counters),
        idle=counters[3] + counters[4],
        cpus=len(os.sched_getaffinity(0)),
        memory=mem["MemTotal"],
        available=mem["MemAvailable"],
    )


def measurements():
    if os.name=="nt":
        from ops.load_probe import sample as windows_sample
        return {"Windows":windows_sample(None)}
    rows = {"Linux": linux()}
    if "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower():
        rows["WSL"] = rows.pop("Linux")
        from .disk_policy import windows_counters

        rows["Windows"] = windows_counters()
    group = Path("/sys/fs/cgroup")
    for path in Path("/proc/self/cgroup").read_text().splitlines():
        if path.startswith("0::"):
            target = group / path[3:].lstrip("/")
            if target.is_dir() and target.resolve().is_relative_to(group):
                group = target
    while group.is_relative_to("/sys/fs/cgroup"):
        if (group / "memory.max").exists():
            maximum = (group / "memory.max").read_text().strip()
            quota, period = (group / "cpu.max").read_text().split()
            if maximum != "max" or quota != "max":
                mem = int(maximum) if maximum != "max" else 1 << 60
                cpus = int(quota) / int(period) if quota != "max" else 1e8
                used = int((group / "cpu.stat").read_text().split()[1])
                total = int(time.monotonic() * 1e6 * cpus)
                rows["cgroup " + str(len(rows))] = dict(
                    total=total,
                    idle=total - used,
                    cpus=cpus,
                    memory=mem,
                    available=mem - int((group / "memory.current").read_text()),
                )
        group = group.parent
    return rows


def sample(hub):
    try:
        current = measurements()
        old = getattr(hub, "previous_load", {})
        hub.previous_load = current
        scopes = []
        for scope, r in current.items():
            if scope not in old:
                return None
            last = old[scope]
            total = r["total"] - last["total"]
            if total <= 0:
                return None
            cpu = max(0, min(100, 100 * (1 - (r["idle"] - last["idle"]) / total)))
            scopes.append(
                dict(
                    scope=scope,
                    cpu=round(cpu, 2),
                    memory=round(100 * (1 - r["available"] / r["memory"]), 2),
                    cpus=r["cpus"],
                    ram_mib=r["memory"] / MIB,
                )
            )
        hub.store.host_reading = (time.monotonic(), current.get("Windows", {}))
        return dict(at=time.time(), scopes=scopes)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None


def limit(load, *, running=False):
    if not load or not load["scopes"] or time.time() - load["at"] > 10:
        return "" if running else "等待主机负载采样"
    for r in load["scopes"]:
        # CPU is an admission threshold only. A busy processor cannot suspend healthy jobs.
        if r["memory"] >= 80:
            return r["scope"] + " 内存达到 80%"
        if not running and r["cpu"] >= 80:
            return r["scope"] + " CPU 达到 80%，等待回落"
    return ""
