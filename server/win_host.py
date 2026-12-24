"""Native Windows single-owner service. Windows T3 has its own independent lifetime."""

import argparse
import contextlib
import json
import msvcrt
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from . import autonomy, backup, gpu_live, kb, load_guard
from .engine import Hub
from .host import health
from .http import LocalHTTP
from .local_imports import worker as import_worker
from .rules import Problem, require, serial
from .storage import Store, now, uid
from .win_ipc import pipe, gateway, request
from .win_sandbox import prepare_runtime, private_root
from .win_t3 import NativeT3, NativeSync, NativeBridge
from .mobile import Phone
from .disk_policy import parse_limit

BASE = Path(__file__).resolve().parents[1]


@contextlib.contextmanager
def leader(root):
    with (root / "state/native.lock").open("a+b") as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as e:
            raise Problem("CONFLICT", "Windows 服务已运行") from e
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def daily_root():
    file = BASE / "local.json"
    if not file.is_file():
        return None
    profile = json.loads(file.read_text(encoding="utf-8-sig"))
    if profile.get("platform") == "windows" and profile.get("daily"):
        return Path(profile["root"])
    return None


def store_for(cfg):
    root = Path(cfg["root"])
    tests = Path(cfg["test_root"])
    require(
        root.is_absolute()
        and root.resolve() == root
        and root != Path(root.anchor)
        and tests.is_absolute()
        and tests.resolve() == tests,
        "请指定本机数据根和隔离测试目录",
    )
    require(
        (root / ".yanxu-windows").is_file() and not (root / ".staging").exists(),
        "未完成 Windows 初始化或迁移",
    )
    st = Store(
        root,
        parse_limit(cfg["budget_mib"]),
        (BASE / "migrations/001.sql").read_text(encoding="utf8"),
        reserve=cfg["reserve_mib"] << 20,
        companion=tests,
    )
    st.native_daily = (
        bool(cfg.get("daily")) and not cfg.get("demo") and root == daily_root()
    )
    return st


def configure(st, cfg):
    runtime = Path(cfg["cpu_runtime"])
    require(
        runtime.resolve() == runtime
        and runtime.parent.name == "environments"
        and runtime.name == "cpu",
        "专属运行库路径不匹配",
    )
    prepare_runtime(runtime)
    hub = Hub(st, BASE, True, autonomous=cfg.get("autonomous", True))
    hub.cpu_runtime = runtime
    card = Path(cfg["gpu_runtime"])
    if cfg.get("gpu_key"):
        require(
            card.resolve() == card
            and card.is_relative_to(st.root.parent / "environments"),
            "GPU 环境路径不匹配",
        )
        try:
            prepare_runtime(card)
            gpu_live.configure(hub, cfg["gpu_key"], card)
        except (ValueError, OSError):
            hub.gpu_reason = "原生 GPU 运行库校验失败"
    return hub


def check_idle(db):
    query = """SELECT 1 FROM objects WHERE (kind='task' AND json_extract(data,'$.status') IN ('running','unknown','leased'))
     OR (kind='gpu_job' AND json_extract(data,'$.status')!='closed' AND json_extract(data,'$.simulated')=0)
     OR (kind='batch' AND json_extract(data,'$.status') IN ('active','stopping'))
     OR (kind='wake' AND json_extract(data,'$.status')='sending') LIMIT 1"""
    return not db.execute(query).fetchone()


def serve(st, cfg):
    with leader(st.root), contextlib.ExitStack() as stack:
        hub = configure(st, cfg)
        stop = threading.Event()
        srv = LocalHTTP(
            hub, cfg["port"], BASE / "web/v3", localhost=cfg.get("localhost", True)
        )
        stack.callback(srv.server_close)
        hub.require_t3 = st.native_daily
        st.upgrade_web()
        autonomy.migrate(hub)
        tasks = []
        audit = st.root / "traces/native-service.jsonl"

        def log(event, **args):
            with audit.open("a", encoding="utf8") as f:
                f.write(serial(dict(at=now(), event=event, **args)) + "\n")

        def periodic(key, fn, interval):
            failed = False
            while not stop.is_set():
                try:
                    fn()
                    if key == "scheduler":
                        hub.service_warning = ""
                    failed = False
                except Exception as exc:
                    if not failed:
                        log(
                            key,
                            kind=type(exc).__name__,
                            frames=[
                                s.name
                                for s in traceback.extract_tb(exc.__traceback__)[-5:]
                            ],
                        )
                    if key == "scheduler":
                        hub.service_warning = "调度暂缓，请检查 Windows 服务日志。"
                    failed = True
                stop.wait(interval)

        def sample():
            hub.load = load_guard.sample(hub)

        def check():
            hub.health = health(hub.cpu_isolated, kb.status())

        hub.health = health(hub.cpu_isolated)
        if st.native_daily:
            t3 = NativeT3(st.root, cfg["model"])
            t3.install()
            bridge = NativeBridge(hub, t3)
            sync = NativeSync(hub)
            bridge.repair()
            phone = Phone.open(hub)
            t3.phone = phone
            stack.enter_context(gateway(hub))
            tasks.extend(
                [
                    (sync.run, stop),
                    (bridge.run, stop),
                    (bridge.wake_loop, stop),
                    (import_worker, hub, stop),
                ]
            )
            if phone:
                tasks.append((phone.run, stop))
        tasks.extend(
            [
                (periodic, "load", sample, 1.3),
                (periodic, "health", check, 18),
                (periodic, "scheduler", hub.tick, 0.38),
                (periodic, "outputs", hub.reconstruction_tick, 2),
                (srv.serve_forever,),
            ]
        )

        def control(req):
            if req == "stop":
                with st.tx(True) as db:
                    if not check_idle(db):
                        return dict(busy=True)
                    hub.closing = True
                    stop.set()
            return dict(native=True, pid=os.getpid(), port=srv.server_port, ok=True)

        signal.signal(signal.SIGINT, lambda *_: stop.set())
        signal.signal(signal.SIGTERM, lambda *_: stop.set())
        stack.enter_context(pipe(st.root / "state/control.pipe", control))
        with st.tx(True) as db:
            db.execute("DELETE FROM controllers WHERE expires<=?", (time.time(),))
            db.execute(
                "UPDATE request_pool SET state='unknown',updated=? WHERE state='active'",
                (time.time(),),
            )
        threads = [
            threading.Thread(target=t[0], args=t[1:], daemon=True) for t in tasks
        ]
        for thread in threads:
            thread.start()
        log("started", pid=os.getpid(), port=srv.server_port, gpu=bool(hub.gpu_profile))
        print("Windows 原生研序已启动", srv.server_port, flush=True)
        try:
            while not stop.wait(0.8):
                require(all(t.is_alive() for t in threads), "Windows 后台线程意外退出")
        finally:
            stop.set()
            srv.closing.set()
            srv.shutdown()
            for thread in threads:
                thread.join(2)
            log("stopped", pid=os.getpid())


def classic_verify(path, runtime, argv=None):
    """Independent verification of a packaged artifact, using the same sandbox."""
    from .win_sandbox import Container, runtime_env, container_sid, grant, identity

    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        root = Path(tmp)
        src = root / "src"
        shutil.copytree(path, src)
        scratch = root / "scratch"
        scratch.mkdir()
        name = identity(root)
        with (
            container_sid(name) as (_, sid),
            (root / "out").open("wb") as out,
            (root / "err").open("wb") as err,
        ):
            grant(src, sid)
            grant(scratch, sid, write=True)
            child = Container(
                name,
                [
                    runtime / "python.exe",
                    "-B",
                    "-s",
                    "-X",
                    "utf8",
                    *(argv or ["verify.py"]),
                ],
                src,
                runtime_env(runtime, scratch, False),
                out,
                err,
            )
            try:
                deadline = time.monotonic() + 21
                while child.poll() is None:
                    if time.monotonic() > deadline:
                        raise subprocess.TimeoutExpired(["verify.py"], 21)
                    time.sleep(0.05)
                code = child.poll()
            finally:
                child.close()
        return subprocess.CompletedProcess(
            ["verify.py"],
            code,
            (root / "out").read_bytes(),
            (root / "err").read_bytes(),
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "serve",
            "status",
            "stop",
            "init",
            "doctor",
            "verify",
            "backup",
            "restore",
        ],
    )
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--destination", type=Path)
    args = parser.parse_args()
    cfg = json.loads(args.config.read_text(encoding="utf-8-sig"))
    root = Path(cfg["root"])
    if args.action in ("status", "stop", "serve"):
        try:
            reply = request(
                root / "state/control.pipe",
                "stop" if args.action == "stop" else "status",
            )
        except (OSError, EOFError):
            reply = None
        if reply:
            require(not reply.get("busy"), "仍有任务或模型派发，请等待完成或在看板暂停")
            if args.action == "stop":
                for _ in range(200):
                    try:
                        with leader(root):
                            print("已停止 Windows 研序")
                            return
                    except Problem:
                        time.sleep(0.1)
                raise TimeoutError("服务停止仍在进行")
            print(serial(reply))
            return
        if args.action != "serve":
            print("Windows 研序未运行")
            return
    if args.action == "init":
        require(not root.exists() and root.resolve() == root, "请选择空白新目录")
        root.mkdir(parents=True)
        private_root(root)
        (root / ".yanxu-windows").write_text("v1")
    if args.action == "restore":
        dest = args.destination
        require(
            dest
            and not dest.exists()
            and dest.resolve() == dest
            and not dest.is_relative_to(root),
            "恢复需要新的隔离目录",
        )
        print(
            serial(
                backup.restore(
                    args.archive,
                    dest,
                    args.sha256,
                    shutil.disk_usage(dest.parent).free - (cfg["reserve_mib"] << 20),
                )
            )
        )
        private_root(dest)
        (dest / ".yanxu-windows").write_text("v1")
        return
    st = store_for(cfg)
    if args.action == "init" and cfg.get("demo"):
        hub = configure(st, cfg)
        with st.tx() as db:
            require(
                not db.execute("select 1 from projects").fetchone(), "演练库已有项目"
            )
        auth = dict(actor="demo", role="human")
        preview = hub.command(
            auth,
            dict(
                action="import.preview",
                args=dict(source="@fixture"),
                request_id=uid("demo"),
            ),
        )
        hub.command(
            auth,
            dict(
                action="project.create",
                args=dict(
                    name="Windows 原生演练",
                    goal="验证本机功能",
                    source="@fixture",
                    paper="隔离样例",
                    skip=True,
                    confirmed=True,
                    signature=preview["signature"],
                ),
                request_id=uid("demo"),
            ),
        )
    if args.action == "serve":
        return serve(st, cfg)
    if args.action == "backup":
        with leader(root):
            target = root / "backups" / (uid("native") + ".zip")
            print(serial(dict(archive=str(target), **backup.snapshot(st, target))))
        return
    hub = configure(st, cfg)
    with st.tx() as db:
        integrity = db.execute("pragma integrity_check").fetchone()[0]
        require(
            integrity == "ok" and not db.execute("pragma foreign_key_check").fetchall(),
            "数据库完整性异常",
        )
        print(
            serial(
                dict(
                    platform="Windows",
                    version="0.6.0",
                    root=str(root),
                    integrity=integrity,
                    cpu=str(hub.cpu_runtime),
                    gpu=bool(hub.gpu_profile),
                    space=st.disk_status(),
                    events=db.execute("select count(*) from events").fetchone()[0],
                )
            )
        )


if __name__ == "__main__":
    try:
        main()
    except Problem as exc:
        print(exc.code, exc.message, file=sys.stderr)
        sys.exit(1)
