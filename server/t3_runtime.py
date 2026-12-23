"""从本机 T3 安装包引导专用 WSL 网页端。保持用户桌面与 ~/.t3 不变。"""

import contextlib
import hashlib
import json
import os
import secrets
from pathlib import Path
import socket
import subprocess
import tarfile
import tempfile
import threading
import sys
import time

from .rules import Problem, require
from .t3_bridge import T3, Offline

ARCHIVE = Path.home() / "research-hub-tests/v02-tools/wsl-runtime.tar.gz"
PIN = "bf4f5fb427ccc44d980f67884252febc8f34f5902ac07734c1cac2b2b33f332e"
FOLDER = "t3-0.1.17-linux-x64"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def setup_binary(store, archive):
    area = store.root / "state" / "t3-runtime"
    dest = area / FOLDER
    exe = dest / "t3"
    require(not area.is_symlink() and not dest.is_symlink(), "T3 运行目录不安全")
    if exe.exists():
        require(
            exe.is_file() and not exe.is_symlink() and (dest / ".yanxu-archive").read_text() == PIN,
            "运行文件与已验证版本不一致",
        )
        return exe
    if archive == ARCHIVE:
        pinned = Path.home() / "research-hub-tests" / "v02-tools" / archive.name
        if pinned.is_file() and not pinned.is_symlink() and digest(pinned) == PIN:
            archive = pinned
    require(
        archive.is_file() and digest(archive) == PIN,
        "需要本机 T3 0.1.17 WSL 运行包。原有安装和个人设置均未被修改。",
        "CAPABILITY_MISSING",
    )
    store.space(620 << 20)
    area.mkdir(exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=area) as tmp:
        with tarfile.open(archive, "r:gz") as packed:
            packed.extractall(tmp, filter="data")
        folder = Path(tmp) / FOLDER
        require((folder / "t3").is_file(), "未找到 WSL 入口")
        (folder / ".yanxu-archive").write_text(PIN)
        folder.rename(dest)
    return exe


def profile(store, resources, binary, port):
    root = store.root / "state" / "t3-workbench"
    require(not root.is_symlink(), "无效 T3 环境")
    home = root / ".t3"
    for folder in [
        root,
        root / "tmp",
        root / "workspace",
        home,
        home / "workflows",
        home / "userdata",
    ]:
        require(not folder.is_symlink(), "T3 数据目录不能包含外部链接")
        folder.mkdir(exist_ok=True, mode=0o700)
    wf = home / "workflows" / "yanxu-review.ts"
    proof = root / "identity.key"
    require(not proof.is_symlink(), "拒绝外部会话文件")
    if not proof.exists():
        with proof.open("xb") as f:
            os.fchmod(f.fileno(), 0o600)
            f.write(secrets.token_bytes(32))
    cfg = home / "userdata" / "settings.json"
    require(not wf.is_symlink() and not cfg.is_symlink(), "拒绝外部 T3 配置")
    src = (resources / "t3" / "yanxu-review.ts").read_text()
    require(
        not wf.exists() or wf.read_text().rstrip() == src.rstrip(), "工作流内容已变，请核对研序专用环境", "CONFLICT"
    )
    if not wf.exists():
        wf.write_text(src)
    settings = (
        json.loads(cfg.read_text())
        if cfg.exists()
        else {
            "telemetry": False,
            "workflowsEnabled": True,
            "defaultRuntimeMode": "approval-required",
        }
    )
    require(settings.get("workflowsEnabled"), "研序专用环境已关闭 Workflows，请在 T3 Labs 中启用")
    mcp = settings.setdefault("mcpServers", {})
    existing = mcp.get("yanxu", {})
    transport = existing.get("transport", existing)
    require(
        not existing
        or (
            transport.get("command") == "/usr/bin/python3"
            and str(store.root / "state" / "research.sock") in transport.get("args", [])
        ),
        "已有其他 MCP 使用 yanxu 名称",
    )
    require(existing.get("enabled", True), "专用环境内的研序 MCP 已被关闭，请在 Tools 中启用")
    mcp["yanxu"] = {
        "enabled": True,
        "transport": {
            "type": "stdio",
            "command": "/usr/bin/python3",
            "args": [
                "-I",
                "-B",
                str(resources / "t3" / "mcp.py"),
                "--socket",
                str(store.root / "state" / "research.sock"),
            ],
            "env": [],
        },
    }
    copy = cfg.with_suffix(".new")
    copy.write_text(json.dumps(settings, ensure_ascii=False, indent=2))
    copy.replace(cfg)
    return T3(binary, home, port)


@contextlib.contextmanager
def service(store, resources, port, archive=ARCHIVE, binary=None, test_provider=None):
    if not port:
        yield None
        return
    require(1024 <= port <= 65535, "无效 T3 网页端口")
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            raise Problem("CONFLICT", "T3 网页端口已被占用，请检查是否已有验收实例。")
    t = profile(store, resources, binary or setup_binary(store, archive), port)
    if test_provider:
        test_provider(t)

    # T3 会在安装页输出包含配对信息的二维码。任何启动输出都不进入普通日志。
    def spawn():
        return subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                str(resources / "server/t3_child.py"),
                str(os.getpid()),
                t.binary,
                str(port),
            ],
            env=t.env,
            cwd=t.home.parent / "workspace",
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

    stop = threading.Event()

    def supervise():
        nonlocal proc
        delay = 1
        while not stop.wait(0.6):
            if proc.poll() is None:
                continue
            t.live = False
            t.info = "T3 服务中断，等待恢复 · 未确认申请不会执行"
            if stop.wait(delay):
                return
            delay = min(30, delay * 2)
            try:
                with socket.socket() as check:
                    check.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    check.bind(("127.0.0.1", port))
                proc = spawn()
                delay = 1
            except OSError:
                continue

    proc = spawn()
    watcher = threading.Thread(target=supervise, daemon=True)

    def wait_ready(timeout):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            require(proc.poll() is None, "专用 T3 启动失败，请确认端口及安装版本")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.4):
                    t.cli("workflow", "questions", timeout=4)
                t.live = True
                t.info = "T3 网页已连接"
                return
            except (OSError, Offline):
                time.sleep(0.22)
        raise Problem("CAPABILITY_MISSING", "专用 T3 启动超时，请核对本机环境")

    def reload_provider():
        # 只重启当前服务持有的 T3 子进程，不停止研序或操作其他 Codex 客户端。
        old = proc
        require(not stop.is_set() and old.poll() is None, "T3 正在恢复，请稍后重试")
        old.terminate()
        old.wait(timeout=6)
        deadline = time.monotonic() + 12
        while proc is old and not stop.wait(0.1) and time.monotonic() < deadline:
            pass
        require(proc is not old and not stop.is_set(), "T3 尚未重启")
        wait_ready(18)

    try:
        wait_ready(35)
        if not test_provider:
            t.reload_provider = reload_provider
        watcher.start()
        yield t
    finally:
        stop.set()
        if watcher.is_alive():
            watcher.join(5)
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
