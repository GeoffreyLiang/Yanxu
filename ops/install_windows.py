"""Offline install into a fresh local Windows directory. Never change another profile."""

import argparse
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
from pathlib import Path

from ops.win_runtime import build
from server import __version__
from server.win_sandbox import private_root, prepare_runtime
from server.win_files import local

BASE = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def save(path, cfg):
    with path.open("x", encoding="utf8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--port", type=int, default=18327)
    p.add_argument("--model", required=True)
    for flag in ("cpu", "gpu", "t3"):
        p.add_argument("--" + flag, type=Path)
    for flag in ("migration", "standalone", "check"):
        p.add_argument("--" + flag, action="store_true")
    a = p.parse_args()
    require(
        os.name == "nt" and sys.version_info >= (3, 13) and struct.calcsize("P") == 8,
        "Use Windows Python 3.13+ x64.",
    )
    require(shutil.which("git.exe"), "Install Git for Windows.")
    require((BASE / "web/v3/app.js").is_file(), "Missing dashboard bundle.")
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            "import psutil,win32job,win32security,websocket",
        ],
        check=True,
    )
    cfgfile = BASE / "local.json"
    require(
        not cfgfile.exists(),
        "Existing local.json retained. Use ops/research.ps1 or a clean checkout.",
    )
    data = local(a.directory)
    require(
        data == data.resolve()
        and not data.exists()
        and data.parent.is_dir()
        and not data.is_relative_to(BASE),
        "Choose a new data directory outside the source tree.",
    )
    require(
        a.cpu
        and (a.cpu / "python.exe").is_file()
        and (a.cpu / "Lib/site-packages/numpy").is_dir(),
        "Pass -CpuPrefix with a dedicated Windows scientific Python prefix.",
    )
    for source in filter(None, [a.cpu, a.gpu]):
        require(
            (source / "DLLs").is_dir()
            and (source / "Lib/site-packages").is_dir()
            and not data.is_relative_to(source.resolve()),
            "Expected standalone Python/Conda prefix with DLLs and Lib/site-packages.",
        )
        require(
            not any(p.is_symlink() or p.is_junction() for p in source.rglob("*")),
            "Use a dedicated prefix without links or junctions.",
        )
    if not a.standalone:
        require(a.t3 and a.t3.is_file(), "Start T3 or supply -T3Exe.")
        settings = Path.home() / ".t3/userdata/settings.json"
        require(settings.is_file(), "Open Windows T3 once and enable Workflows.")
        profile = json.loads(settings.read_text(encoding="utf-8-sig"))
        require(
            profile.get("workflowsEnabled")
            and "yanxu" not in profile.get("mcpServers", {}),
            "Enable Workflows and check for another Yanxu registration before installing.",
        )
    if not a.migration:
        with socket.socket() as check:
            check.bind(("127.0.0.1", a.port))
    print("Windows preflight OK", __version__)
    if a.check:
        return
    data.mkdir()
    private_root(data)
    (data / "tests").mkdir()
    (BASE / "outputs/win-native").mkdir(exist_ok=True, parents=True)
    for name, source in [("cpu", a.cpu), ("gpu", a.gpu)]:
        if source:
            dest = data / "environments" / name
            build(dest, source, source / "Lib/site-packages")
            prepare_runtime(dest)
    cfg = dict(
        platform="windows",
        installer=__version__,
        root=str(data / "hub"),
        test_root=str(data / "tests"),
        python=sys.executable,
        t3_exe=str(a.t3 or ""),
        cpu_runtime=str(data / "environments/cpu"),
        gpu_runtime=str(data / "environments/gpu"),
        gpu_key="",
        model=a.model,
        port=a.port,
        daily=not a.standalone,
        migration=a.migration,
        localhost=True,
        autonomous=True,
        budget_mib="auto",
        reserve_mib=2048,
    )
    save(cfgfile, cfg)
    if a.migration:
        print(
            "Offline migration target prepared. Do not start until win_switch activate."
        )
        return

    def init(path):
        subprocess.run(
            [
                sys.executable,
                "-E",
                "-s",
                "-B",
                "-X",
                "utf8",
                "-m",
                "server.win_host",
                "init",
                "--config",
                str(path),
            ],
            check=True,
        )

    init(cfgfile)
    demo = BASE / "native.demo.local.json"
    save(
        demo,
        dict(
            cfg,
            root=str(data / "demo"),
            port=18427 if a.port != 18427 else 18428,
            daily=False,
            demo=True,
            budget_mib=512,
        ),
    )
    init(demo)
    print("Windows data initialized. GPU remains off until local verification.")


if __name__ == "__main__":
    main()
