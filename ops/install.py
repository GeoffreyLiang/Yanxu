"""Prepare a fresh Yanxu installation inside the selected WSL user's home."""

import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

from experience import TOOLS
from server import __version__, host
from server.rules import Problem, require
from server.t3_runtime import PIN, digest, setup_binary
from server.storage import Store
from server.disk_policy import parse_limit,headroom

BASE = Path(__file__).resolve().parents[1]
NPM = "https://registry.npmjs.org/@openai/codex/-/codex-0.179.0-linux-x64.tgz"
NPM_SHA512 = (
    "4+3scHuHLyLkwveuIEifTvBeNJq+P66Y1S/e/b6DhJ07egobs0yjfLqDt4eLgrKHqGjjZOZGPC7D6ExlGWBMqA=="
)
PREFIX = "package/vendor/x86_64-unknown-linux-musl/bin/"


def linux_path(windows):
    return subprocess.check_output(["wslpath", "-a", "-u", windows], text=True).strip()


def download_tools(dest):
    sha = hashlib.sha512()
    with tempfile.TemporaryFile(dir=dest) as archive:
        with urllib.request.urlopen(NPM, timeout=90) as r:
            while buf := r.read(1 << 20):
                require(archive.tell() + len(buf) <= 256 << 20, "Codex 下载超出限额")
                sha.update(buf)
                archive.write(buf)
        require(sha.digest() == base64.b64decode(NPM_SHA512), "Codex 包 SHA-512 不匹配")
        archive.seek(0)
        with tarfile.open(fileobj=archive, mode="r:gz") as tar:
            for name in TOOLS:
                member = tar.getmember(PREFIX + name)
                require(member.isfile() and member.size < 360 << 20, "异常的 Codex 包成员")
                with tar.extractfile(member) as src, (dest / name).open("xb") as out:
                    shutil.copyfileobj(src, out)


def prepare_tools(tools, source, offline):
    for name, expected in TOOLS.items():
        file = tools / name
        require(not file.is_symlink(), "拒绝使用链接工具")
        if file.exists():
            require(file.is_file() and digest(file) == expected, "已有 Codex 文件版本不同，未覆盖")
    if all((tools / name).exists() for name in TOOLS):
        return
    with tempfile.TemporaryDirectory(dir=tools) as tmp:
        tmp = Path(tmp)
        if source:
            for name in TOOLS:
                file = Path(source) / name
                require(
                    file.is_file() and not file.is_symlink() and file.stat().st_size < 360 << 20,
                    "离线目录应包含 codex 与 codex-code-mode-host",
                )
                shutil.copyfile(file, tmp / name)
        else:
            require(not offline, "离线安装需要已校验的 Codex 二进制目录")
            download_tools(tmp)
        for name, expected in TOOLS.items():
            require(digest(tmp / name) == expected, "Codex 二进制校验失败")
            (tmp / name).chmod(0o700)
        for name in TOOLS:
            if not (tools / name).exists():
                os.link(tmp / name, tools / name)


def prepare(cfg, options):
    require(
        sys.version_info >= (3, 12) and platform.machine() == "x86_64" and os.getuid() != 0,
        "需要 x86_64 WSL、Python 3.12+ 和普通用户",
    )
    for tool in ("git", "node", "bwrap"):
        require(os.access("/usr/bin/" + tool, os.X_OK), "缺少依赖 " + tool)
    subprocess.run(["/usr/bin/node", "-e", "require('ws')"], check=True, cwd="/", timeout=10)
    require(host.cpu_check(BASE / "fixtures/original"), "bubblewrap 隔离自检未通过")
    require(
        all(
            (BASE / "web/v3" / file).is_file()
            for file in ("index.html", "app.js", "app.css", "mark.svg")
        ),
        "缺少预构建界面",
    )
    home = Path.home().resolve()
    root, lab = (Path(cfg[key]).expanduser() for key in ("root", "test_root"))
    for d in (root, lab):
        require(
            d.is_absolute()
            and d.resolve() == d
            and d.is_relative_to(home)
            and d != home
            and d.parent.is_dir()
            and not d.is_symlink(),
            "数据目录应在当前 Linux 用户主目录下",
        )
    require(not root.is_relative_to(lab) and not lab.is_relative_to(root), "数据区和测试区必须分离")
    host.usable(root, BASE)
    for path in (root/"state/research.sock", lab/"yr-abcdefgh/yt-abcdefgh/data/state/research.sock"):
        require(len(os.fsencode(path)) < 108,"WSL socket path too long. Choose shorter DataRoot and TestRoot paths.")
    marker = root / "state/.yanxu-install"
    require(not (root / "state").is_symlink() and not marker.is_symlink(), "拒绝链接目录")
    if root.exists() and any(root.iterdir()):
        require(
            marker.is_file() and marker.read_text().strip() == str(BASE),
            "已有其他安装的数据。请从原目录打开，或指定全新的数据与测试目录",
        )
    if lab.exists():
        require(
            lab.is_dir() and (not any(lab.iterdir()) or (lab / ".research-tests").is_file()),
            "测试目录已被占用",
        )
    require(cfg["port"] != cfg["t3_port"], "服务端口不能相同")
    require(re.fullmatch(r"[A-Za-z0-9_./:-]{1,150}", options["model"]), "模型名格式无效")
    archive = Path(linux_path(cfg["t3_exe"])).parent / "resources/wsl-runtime.tar.gz"
    require(archive.is_file() and digest(archive) == PIN, "T3 Code 0.1.17 x64 的运行包校验失败")
    cfg["t3_archive"] = str(archive)
    if options.get("python"):
        cfg["windows_python"] = linux_path(options["python"])
    probe=linux_path(cfg["windows_python"]) if ":" in cfg["windows_python"] else cfg["windows_python"]
    args=[probe,"-I","-B","-X","utf8",subprocess.check_output(["wslpath","-w",str(BASE/"ops/load_probe.py")],text=True).strip(),cfg["distro"]]
    stats=json.loads(subprocess.check_output(args,text=True,timeout=10))
    require(stats.get("disk_free",0)>0,"Windows volume probe failed")
    try:
        running = host.local_call(root, "ping") == "research-hub-v2"
    except OSError:
        running = False
    if not running:
        for port in [cfg["port"], cfg["t3_port"]]:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", port))
    print(
        f"Yanxu {__version__} preflight OK · WSL x64 / Python / Git / bubblewrap / Node ws / T3 0.1.17"
    )
    if options["check"] or running:
        return running
    limit=parse_limit(cfg["budget_mib"])
    reserve=cfg.get("reserve_mib",2048)<<20
    if not marker.exists():
        require(headroom(root,lab,limit,reserve)>=1500<<20,"预留后的可用空间不足 1500 MiB")
    tools = lab / "v02-tools"
    require(not tools.is_symlink(), "测试工具目录不能是链接")
    store = Store(
        root, limit, (BASE / "migrations/001.sql").read_text(), companion=lab, reserve=reserve
    )
    (root / "state/.research-hub").touch(exist_ok=True)
    if not marker.exists():
        marker.write_text(str(BASE))
    with host.leadership(root):
        lab.mkdir(exist_ok=True, mode=0o700)
        (lab / ".research-tests").touch(exist_ok=True)
        tools.mkdir(mode=0o700, exist_ok=True)
        cached = tools / archive.name
        require(not cached.is_symlink(), "缓存不可为链接")
        if not cached.exists():
            store.space(archive.stat().st_size)
            with tempfile.TemporaryDirectory(dir=tools) as tmp:
                file = Path(tmp) / archive.name
                shutil.copyfile(archive, file)
                require(digest(file) == PIN, "T3 复制校验失败")
                os.link(file, cached)
        require(digest(cached) == PIN, "T3 缓存校验失败，请检查原文件")
        if not all((tools / name).exists() for name in TOOLS):
            store.space(640 << 20)
        prepare_tools(tools, options.get("bin"), options["offline"])
        binary = setup_binary(store, cached)
        for name, expected in TOOLS.items():
            dest = binary.parent / name
            require(not dest.is_symlink(), "Codex 目标不可为链接")
            if not dest.exists():
                store.space((tools / name).stat().st_size)
                with tempfile.TemporaryDirectory(dir=binary.parent) as tmp:
                    copy = Path(tmp) / name
                    shutil.copyfile(tools / name, copy)
                    copy.chmod(0o700)
                    os.link(copy, dest)
            require(digest(dest) == expected, "已有运行时 Codex 版本不同，未覆盖")
        work = root / "state/t3-workbench"
        codex_home = work / ".codex"
        config = codex_home / "config.toml"
        require(
            not any(path.is_symlink() for path in (work, codex_home, config)),
            "拒绝外部模型配置链接",
        )
        codex_home.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not config.exists():
            with config.open("x") as f:
                f.write(
                    "model = "
                    + json.dumps(options["model"])
                    + "\ncheck_for_update_on_startup = false\n"
                )
        subprocess.run(
            [binary.parent / "codex", "--version"],
            env={"HOME": str(work), "PATH": "/usr/bin:/bin"},
            check=True,
            cwd=work,
            timeout=12,
        )
    return False


def main():
    os.umask(0o077)
    options = json.loads(base64.b64decode(sys.argv[1]).decode())
    path = BASE / "local.json"
    require(not path.is_symlink(), "配置不可为链接")
    if path.exists():
        cfg = json.loads(path.read_text(encoding="utf-8-sig"))
        require(
            cfg.get("installer") in ("0.0.2", "0.5.1", __version__) and cfg.get("distro") == options["distro"],
            "已有不同安装配置，未修改。请核对 local.json",
        )
    else:
        cfg = json.loads((BASE / "local.example.json").read_text())
        cfg.update(
            installer=__version__,
            t3_exe=options["exe"],
            distro=options["distro"],
            root=options["root"],
            test_root=options["lab"],
            port=options["port"],
            t3_port=options["web"],
            localhost=options["localhost"],
            desktop=True,
        )
    original=path.read_bytes() if path.exists() else None
    upgrade=cfg.get("installer") in ("0.0.2","0.5.1")
    running = prepare(cfg, options)
    if upgrade and not options["check"]:
        require(not running,"Stop the existing Yanxu service before upgrading")
        require(path.read_bytes()==original,"local.json changed during installation")
        cfg.update(installer=__version__)
        cfg.setdefault("autonomous",False)
        cfg.setdefault("gpu_runtime","")
        cfg.setdefault("reserve_mib",2048)
        backup=BASE/"before-v0.6.0.local.json"
        with backup.open("xb") as fp:
            fp.write(original)
        (BASE/"outputs").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=BASE/"outputs") as tmp:
            next_path=Path(tmp)/"local.json"
            next_path.write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
            os.replace(next_path,path)
        print("Existing local settings retained. Autonomous execution remains opt-in on upgrade.")
    if not options["check"] and not path.exists():
        with path.open("x", encoding="utf8", newline="\n") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
            f.write("\n")
    print("YANXU_RUNNING" if running else "YANXU_READY")


if __name__ == "__main__":
    try:
        main()
    except Problem as exc:
        sys.exit(exc.message)
    except (OSError, ValueError, KeyError, tarfile.TarError, subprocess.SubprocessError) as exc:
        sys.exit(f"Installation failed: {type(exc).__name__} {str(exc)[:180]}")
