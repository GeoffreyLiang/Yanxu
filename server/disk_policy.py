"""WSL and virtual disk backing volume admission. No project data is moved."""

import json
import os
from pathlib import Path
import subprocess

from .rules import require, Problem

MIB = 1 << 20


def parse_limit(value):
    if value == "auto":
        return None
    require(
        isinstance(value, (str, int)) and str(value).isdigit() and int(value) >= 16,
        "容量应为至少 16 MiB 或 auto",
    )
    return int(value) * MIB


def windows_counters():
    cfg=Path(__file__).resolve().parents[1]/"local.json"
    python=json.loads(cfg.read_text(encoding="utf-8-sig")).get("windows_python") if cfg.exists() else None
    probe = Path(__file__).resolve().parents[1] / "ops/load_probe.py"
    path = subprocess.check_output(
        ["wslpath", "-w", str(probe)], text=True, timeout=2
    ).strip()
    return json.loads(
        subprocess.check_output(
            [
                python or "python.exe",
                "-I",
                "-B",
                path,
                os.environ["WSL_DISTRO_NAME"],
            ],
            timeout=4,
        )
    )


def host_disk():
    if os.name=="nt":
        return {}
    if "microsoft" not in Path("/proc/sys/kernel/osrelease").read_text().lower():
        return {}
    try:
        row = windows_counters()
        require(
            row.get("disk_drive") and type(row.get("disk_free")) is int,
            "未能核实虚拟磁盘所在盘",
            "DISK_BUDGET",
        )
        return row
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as e:
        raise Problem(
            "DISK_BUDGET", "未能核实 Ubuntu 所在 Windows 盘，暂停新增写入"
        ) from e


def available(root, limit, used, reserve, host):
    require(type(reserve) is int and reserve >= 0, "磁盘保留量无效")
    if os.name=="nt":
        import shutil
        free=shutil.disk_usage(root).free
        remaining=free-reserve
        if limit is not None:
            remaining=min(remaining,limit-used)
        return dict(limit=limit,remaining=max(0,remaining),windows_drive=Path(root).drive,
                    windows_free=free,wsl_free=None,reserve=reserve)
    fs = os.statvfs(root)
    free = fs.f_bavail * fs.f_frsize
    windows = host.get("disk_free")
    capacity = free - reserve
    if windows is not None:
        capacity = min(capacity, windows - reserve)
    if limit is not None:
        capacity = min(capacity, limit - used)
    return dict(
        limit=limit,
        remaining=max(0, capacity),
        windows_drive=host.get("disk_drive"),
        windows_free=windows,
        wsl_free=free,
        reserve=reserve,
    )


def headroom(root, companion, limit, reserve):
    from .storage import disk_used

    used = (
        sum(disk_used(p) for p in (root, companion) if p and p.exists())
        if limit is not None
        else 0
    )
    return available(
        root if root.exists() else root.parent, limit, used, reserve, host_disk()
    )["remaining"]


def test_headroom():
    cfg = json.loads(
        (Path(__file__).resolve().parents[1] / "local.json").read_text(
            encoding="utf-8-sig"
        )
    )
    return headroom(
        Path(cfg["root"]).expanduser(),
        Path(cfg["test_root"]).expanduser(),
        parse_limit(cfg["budget_mib"]),
        cfg.get("reserve_mib", 2048) * MIB,
    )
