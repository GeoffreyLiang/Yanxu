"""本机服务生命周期。主进程前台运行，不注册自启动或持久定时器。"""

import argparse
import contextlib
import csv
import os
if os.name!="nt":
    import fcntl
import platform
import shutil
import signal
import socket
import sqlite3
import subprocess
import threading
import time
from pathlib import Path

from . import backup, kb
from .engine import Hub
from .http import LocalHTTP
from .rules import ACTIVE, Problem, require, serial
from .storage import Store, now, uid
from .worker import sandbox


def device():
    exe = shutil.which("nvidia-smi") or "/usr/lib/wsl/lib/nvidia-smi"
    try:
        cmd = [
            exe,
            "--query-gpu=index,name,memory.total,memory.free,driver_version",
            "--format=csv,noheader,nounits",
        ]
        raw = subprocess.run(cmd, capture_output=True, timeout=4, check=True).stdout.decode()
        rows = list(csv.reader(raw.splitlines(), skipinitialspace=True))
        return [
            {"index": x[0], "name": x[1], "total": int(x[2]), "free": int(x[3]), "driver": x[4]}
            for x in rows
        ]
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return []


def cpu_check(data):
    try:
        cmd = sandbox(
            data,
            [
                "-c",
                'import os;assert not any(os.path.exists(k) for k in ("/mnt","/dev/dxg","/home","/etc/passwd")); print("cpu-only")',
            ],
            5,
        )
        result = subprocess.run(
            cmd, capture_output=True, timeout=7, cwd=data, env={"PATH": "/usr/bin:/bin"}
        )
        return result.returncode == 0 and b"cpu-only" in result.stdout
    except (OSError, subprocess.SubprocessError):
        return False


def health(isolated, knowledge=None):
    devices = device()
    return dict(
        cpu=isolated,
        desktop="manual",
        gpu=devices[0] if devices else None,
        gpus=devices,
        updated=time.time(),
        global_quota=False,
        gpu_enforced=False,
        knowledge=knowledge or {"ready": False, "state": "未刷新"},
    )


def diagnose(resources, include_kb=False):
    return {
        "os": platform.system(),
        "kernel": platform.release(),
        "user": os.getuid(),
        "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
        "git": subprocess.check_output(["/usr/bin/git", "--version"]).decode().strip(),
        "web": all(
            (resources / "web/v3" / x).is_file()
            for x in ["app.js", "app.css", "index.html", "mark.svg"]
        ),
        **health(cpu_check(resources / "fixtures/original"), kb.status() if include_kb else None),
    }


@contextlib.contextmanager
def leadership(root):
    with (root / "state" / "service.lock").open("a+") as f:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Problem("CONFLICT", "当前服务已运行。请从已有服务打开或先安全停止。")
        try:
            yield
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def local_call(root, verb):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(4)
        client.connect(str(root / "state" / "control.sock"))
        client.sendall(verb.encode("ascii"))
        return client.recv(2048).decode()


def serve(store, resources, port, t3_port=0, on_ready=None, localhost=False, desktop=False, autonomous=False, gpu_key=None, cpu_runtime=None, **runtime):
    from .t3_runtime import service
    from .t3_bridge import Bridge
    from .t3_socket import gateway

    with leadership(store.root), contextlib.ExitStack() as stack:
        require((resources / "web/v3/app.js").is_file(), "尚未构建本地界面")
        srv = LocalHTTP(
            Hub(store, resources, cpu_check(resources / "fixtures/original"),autonomous=autonomous),
            port,
            resources / "web/v3",
            localhost=localhost,
        )
        hub = srv.hub
        if autonomous and cpu_runtime:
            runtime_path=Path(cpu_runtime).expanduser().resolve()
            require(runtime_path.is_relative_to(Path.home()) and runtime_path!=Path.home()
                and (runtime_path/"bin/python3.10").is_file() and (runtime_path/"lib").is_dir(),
                "科研 Python 环境不存在或路径不正确")
            hub.cpu_runtime=runtime_path
        if gpu_key:
            from .gpu_live import configure
            configure(hub,gpu_key)
        if autonomous:
            from .autonomy import migrate
            migrate(hub)
        hub.require_t3 = True
        stack.callback(srv.server_close)
        if t3_port:
            t3 = stack.enter_context(service(store, resources, t3_port, **runtime))
            store.upgrade_web()
            bridge = Bridge(hub, t3)
            if on_ready is None and hasattr(t3, "reload_provider"):
                from .t3_desktop import install_read_guides
                from .t3_presets import Presets

                install_read_guides(t3)
                t3.presets = Presets(t3)
            if desktop:
                from .t3_desktop import DesktopSync

                desktop_sync = DesktopSync(hub)
            from .mobile import Phone

            phone = Phone.open(hub)
            stack.enter_context(gateway(hub))
        hub.health = health(hub.cpu_isolated)
        stopping = threading.Event()
        control = store.root / "state" / "control.sock"
        audit = store.root / "traces" / "service.jsonl"

        def log(status, **extra):
            if audit.exists() and audit.stat().st_size > 2**20:
                audit.replace(audit.with_suffix(".previous"))
            with audit.open("a", encoding="utf8") as fp:
                fp.write(serial(dict(at=now(), status=status, **extra)) + "\n")

        def monitor():
            from .load_guard import sample
            while not stopping.is_set():
                hub.load=sample(hub)
                stopping.wait(1.5)

        def loop():
            while not stopping.wait(0.35):
                try:
                    hub.tick()
                    hub.service_warning = ""
                except Exception as exc:
                    msg = "调度复查异常，已保留现场。请检查运行记录。"
                    if hub.service_warning != msg:
                        log("scheduler-error", kind=type(exc).__name__)
                    hub.service_warning = msg

        def watch():
            info = kb.status()
            while not stopping.is_set():
                hub.health = health(hub.cpu_isolated, info)
                if stopping.wait(15):
                    break

        def check_outputs():
            while not stopping.wait(1.5):
                try:
                    hub.reconstruction_tick()
                except Exception as exc:
                    log("reconstruction-error", kind=type(exc).__name__)
                    if stopping.wait(10):
                        break

        def open_link():
            return srv.origin + "/#login=" + srv.ticket()

        def answer():
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
                if control.is_socket():
                    control.unlink()
                sock.bind(str(control))
                control.chmod(0o600)
                sock.listen(4)
                sock.settimeout(0.4)
                while not stopping.is_set():
                    try:
                        peer, _ = sock.accept()
                    except socket.timeout:
                        continue
                    with peer:
                        peer.settimeout(1)
                        try:
                            verb = peer.recv(80)
                            if verb == b"open":
                                peer.sendall(open_link().encode())
                            elif verb == b"stop":
                                peer.sendall(b"stopping")
                                stopping.set()
                            elif verb == b"ping":
                                peer.sendall(b"research-hub-v2")
                            else:
                                peer.sendall(b"denied")
                        except OSError:
                            pass

        def signal_exit(*_):
            stopping.set()

        signal.signal(signal.SIGTERM, signal_exit)
        signal.signal(signal.SIGINT, signal_exit)
        # 权限绑定到具体控制端。服务重启后等待新心跳，已确认批次按保存的期限续跑。
        with store.tx(True) as db:
            db.execute("DELETE FROM controllers WHERE expires<=?", (time.time(),))
            db.execute(
                "UPDATE request_pool SET state='unknown',updated=? WHERE state='active'",
                (time.time(),),
            )
        threads = [
            threading.Thread(target=worker, daemon=True)
            for worker in [srv.serve_forever, loop, watch, check_outputs, answer]
        ]
        if autonomous:
            threads.insert(-1,threading.Thread(target=monitor,daemon=True))
        if t3_port:
            from .local_imports import worker as import_worker

            threads.insert(-1, threading.Thread(target=import_worker, args=(hub, stopping), daemon=True))
            threads.insert(-1, threading.Thread(target=bridge.run, args=(stopping,), daemon=True))
            threads.insert(
                -1, threading.Thread(target=bridge.wake_loop, args=(stopping,), daemon=True)
            )
            bridge.repair()
            if desktop:
                threads.insert(-1, threading.Thread(target=desktop_sync.run, args=(stopping,), daemon=True))
            if phone:
                threads.insert(
                    -1, threading.Thread(target=phone.run, args=(stopping,), daemon=True)
                )
        for t in threads:
            t.start()
        log("started", pid=os.getpid(), port=port)
        try:
            if on_ready:
                on_ready(hub)
            print("OPEN " + open_link(), flush=True)
            print("本机服务已启动。Ctrl+C 或停止入口可安全退出。", flush=True)
            while not stopping.wait(0.5):
                if not threads[0].is_alive() or not threads[-1].is_alive():
                    raise RuntimeError("control not running")
        finally:
            stopping.set()
            srv.closing.set()
            srv.shutdown()
            srv.server_close()
            for thread in threads:
                thread.join(2)
            with store.tx(True) as db:
                for row in db.execute("SELECT id FROM projects").fetchall():
                    c = hub.sysctx(db, row["id"])
                    db.execute("DELETE FROM controllers WHERE project=?", (c.pid,))
                    for t in c.items("task"):
                        if t["status"] in ACTIVE:
                            hub.cancel(c, t, "服务停止")
                    for batch in c.items("batch", status="active"):
                        hub.batch_revoke_by_shutdown(c, batch)
                    c.event("service.stop", c.pid)
            pending = []
            for _ in range(50):
                hub.tick()
                with store.tx() as db:
                    pending = [
                        r[0]
                        for r in db.execute(
                            "SELECT id FROM objects WHERE kind='task' AND json_extract(data,'$.status') IN ('running','leased','unknown')"
                        )
                    ]
                if not pending:
                    break
                time.sleep(0.12)
            log("stopped", unresolved=pending)
            if control.is_socket():
                control.unlink()
            if pending:
                print("未核实的任务：" + ", ".join(pending), flush=True)
            print("服务已退出。", flush=True)


def usable(root, resources):
    require(
        not root.is_relative_to(resources) and not resources.is_relative_to(root),
        "程序和运行目录不能重叠",
        "SCOPE_DENIED",
    )
    require(
        root != Path("/") and not root.is_relative_to("/mnt"),
        "运行根必须在 WSL 本地文件系统",
        "SCOPE_DENIED",
    )
    if root.exists():
        require(root.is_dir(), "运行根不是目录")
        if any(root.iterdir()):
            require((root / "state/.research-hub").is_file(), "拒绝覆盖已有的非本系统目录")


def main(resources):
    os.umask(0o077)
    parser = argparse.ArgumentParser(prog="research")
    parser.add_argument(
        "action",
        choices=[
            "init",
            "serve",
            "open",
            "status",
            "stop",
            "doctor",
            "backup",
            "restore",
            "verify",
        ],
    )
    parser.add_argument("--gpu-key")
    parser.add_argument("--cpu-runtime")
    parser.add_argument("--autonomous",action="store_true")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--test-root", type=Path)
    parser.add_argument("--budget-mib")
    parser.add_argument("--reserve-mib",type=int,default=2048)
    parser.add_argument("--port", type=int, default=18327)
    parser.add_argument("--t3-port", type=int, default=0)
    parser.add_argument("--desktop", action="store_true", help="为正式项目建立 T3 桌面主会话")
    parser.add_argument(
        "--localhost", action="store_true", help="允许从本机 localhost 看板自动登录"
    )
    parser.add_argument("--t3-archive", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--knowledge", action="store_true")
    a = parser.parse_args()
    require(os.getuid() != 0, "请在普通 Ubuntu 账户下运行")
    if a.action == "doctor":
        print(serial(diagnose(resources, a.knowledge)))
        return
    require(
        a.root is not None and a.budget_mib and a.reserve_mib>=0,
        "需要数据根和以 MiB 为单位的预算",
    )
    root = a.root.expanduser().resolve()
    test_root = a.test_root.expanduser().resolve() if a.test_root else None
    if test_root:
        require(
            test_root.is_relative_to(Path.home())
            and test_root != Path.home()
            and not test_root.is_relative_to(root)
            and not root.is_relative_to(test_root),
            "测试根必须为主目录下的独立位置",
        )
    from .disk_policy import parse_limit,headroom
    limit=parse_limit(a.budget_mib)
    reserve=a.reserve_mib<<20
    usable(root, resources)

    def existing():
        try:
            return local_call(root, "ping") in ("research-hub-v1", "research-hub-v2")
        except OSError:
            return False

    if a.action in ("open", "status", "stop") or a.action == "serve" and existing():
        if not existing():
            print("未运行。")
            return
        if a.action == "open" or a.action == "serve":
            require(
                a.action == "open" or local_call(root, "ping") == "research-hub-v2",
                "v0.1 仍在运行。请使用独立演示入口，或在核对任务后停止旧版再启动。",
                "CONFLICT",
            )
            print("OPEN " + local_call(root, "open"), flush=True)
        elif a.action == "stop":
            local_call(root, "stop")
            for i in range(180):
                try:
                    with leadership(root):
                        print("服务已停止。")
                        return
                except Problem:
                    time.sleep(0.1)
            raise Problem("OUTCOME_UNKNOWN", "停止仍在进行，核对服务日志后重试。")
        else:
            print("运行中 · " + str(root))
        return
    if a.action == "restore":
        require(a.destination and a.archive and a.sha256, "需要备份地址、摘要与新的空目标位置")
        dest = a.destination.expanduser().resolve()
        usable(dest, resources)
        require(
            not dest.is_relative_to(root) and not root.is_relative_to(dest),
            "隔离恢复位置不可与原根重叠",
        )
        remaining=headroom(root,test_root,limit,reserve)
        result = backup.restore(a.archive, dest, a.sha256, remaining)
        (dest / "state/.research-hub").write_text("v1\n")
        print(serial(result))
        return
    if a.action != "init" and a.action != "serve":
        require((root / "state/hub.db").is_file(), "未初始化")
    db = Store(
        root,
        limit,
        (resources / "migrations/001.sql").read_text(encoding="utf8"),
        companion=test_root, reserve=reserve,
    )
    marker = root / "state/.research-hub"
    if not marker.exists():
        marker.write_text("v1\n")
    if a.action == "serve":
        serve(
            db,
            resources,
            a.port,
            a.t3_port,
            localhost=a.localhost,
            desktop=a.desktop,
            autonomous=a.autonomous,gpu_key=a.gpu_key,cpu_runtime=a.cpu_runtime,
            **({"archive": a.t3_archive} if a.t3_archive else {}),
        )
        return
    if a.action == "init":
        print(serial(db.space()))
        return
    with leadership(root):
        if a.action == "backup":
            target = root / "backups" / (uid("snapshot") + ".zip")
            print(serial({"archive": str(target), **backup.snapshot(db, target)}))
        elif a.action == "verify":
            with db.tx() as con:
                integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
                require(
                    integrity == "ok" and not con.execute("PRAGMA foreign_key_check").fetchall(),
                    "数据库检查失败",
                )
                print(
                    serial(
                        {
                            "integrity": integrity,
                            "events": con.execute("SELECT COUNT(*) FROM events").fetchone()[0],
                            "unresolved": [
                                r[0]
                                for r in con.execute(
                                    "SELECT request FROM operations WHERE state='pending'"
                                )
                            ],
                            "space": db.space(),
                        }
                    )
                )
