"""Single WSL GPU executor. No model command can select a host executable or another device."""

import contextlib
import math
import os
if os.name!="nt":
    import fcntl
import secrets
import time
import signal
import subprocess
from pathlib import Path
from .rules import require, fingerprint, Problem
from .worker import sandbox, atomic, process, read, boot, owned
from .meter import account, gpu_usage, HOUR
from .autonomy import notice

SMI = str(Path(os.environ["SystemRoot"])/"System32/nvidia-smi.exe") if os.name=="nt" else "/usr/lib/wsl/lib/nvidia-smi"
MIB = 1 << 20
MARGIN = 1024
SHARING = dict(
    max_mib=8192,
    max_jobs=3,
    same_idea=True,
    overlap_billed_once=True,
    margin_mib=MARGIN,
)
# The broker, never the proposed script, owns this launcher and all timing files.
BOOTSTRAP = """import os,sys,runpy,torch
assert torch.cuda.is_available() and torch.cuda.device_count()==1
torch.cuda.set_per_process_memory_fraction(min(1.,int(os.environ['YANXU_GPU_MIB'])*1048576/torch.cuda.get_device_properties(0).total_memory))
torch.empty(1,device='cuda')
torch.cuda.synchronize()
sys.path.insert(0,'/src')
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name='__main__')
torch.cuda.synchronize()
"""


def query():
    try:
        raw = subprocess.check_output(
            [
                SMI,
                "--query-gpu=uuid,name,driver_version,memory.total,memory.free",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            timeout=3,
            stderr=subprocess.DEVNULL,
        )
        uuid, name, driver, total, free = [v.strip() for v in raw.strip().split(",")]
        require(
            uuid.startswith("GPU-") and "\n" not in raw.strip(),
            "仅支持已验收的单卡环境",
        )
        return dict(
            uuid=uuid, name=name, driver=driver, total=int(total), free=int(free)
        )
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        raise Problem("CAPABILITY_MISSING", "无法核实唯一的本机 GPU") from e


def profile(runtime=None):
    card = query()
    if os.name=="nt":
        runtime=Path(runtime).resolve(strict=True)
        torch=runtime/"Lib/site-packages/torch"
        signatures=[]
        for f in (runtime/"python.exe",torch/"lib/torch_cuda.dll",torch/"version.py",runtime/"yanxu-runtime.json"):
            require(f.resolve()==f and f.is_file(),"GPU Python 环境无效")
            signatures.append([f.stat().st_size,f.stat().st_mtime_ns])
        return dict(name=card["name"],uuid=card["uuid"],driver=card["driver"],total=card["total"],
                    runtime=str(runtime),key=fingerprint([card["uuid"],card["driver"],str(runtime),signatures,"win-appcontainer-v1"]))
    drivers = list(Path("/usr/lib/wsl/drivers").glob("*/libcuda.so.1.1"))
    require(
        len(drivers) == 1 and Path("/dev/dxg").is_char_device(),
        "WSL GPU 设备或驱动变化",
    )
    import json
    cfg=Path(__file__).resolve().parents[1]/"local.json"
    prefix=json.loads(cfg.read_text(encoding="utf-8-sig")).get("gpu_runtime") if cfg.is_file() else None
    require(isinstance(prefix,str) and prefix,"请设置 gpu_runtime 为独立的 WSL Python 环境路径")
    runtime = Path(prefix).expanduser().resolve()
    require(runtime.is_relative_to(Path.home()) and runtime!=Path.home(),"GPU 运行环境应在当前 WSL 用户主目录下")
    # Read-only runtime. Never expose the rest of the home directory.
    signatures = []
    for f in [
        runtime / "bin/python3.10",
        runtime / "lib/python3.10/site-packages/torch/lib/libtorch_cuda.so",
        runtime / "lib/python3.10/site-packages/torch/version.py",
    ]:
        require(
            f.resolve().is_relative_to(runtime) and f.is_file(), "GPU Python 环境无效"
        )
        signatures.append([f.stat().st_size, f.stat().st_mtime_ns])
    return dict(
        name=card["name"],
        uuid=card["uuid"],
        driver=card["driver"],
        total=card["total"],
        runtime=str(runtime),
        drivers=str(drivers[0].parent),
        key=fingerprint(
            [card["uuid"], card["driver"], str(drivers[0]), signatures, "yx-cuda-v1"]
        ),
    )


def configure(hub, key, runtime=None):
    if not key:
        return
    try:
        p = profile(runtime) if os.name=="nt" else profile()
        require(
            hub.cpu_isolated and hub.store.autonomous and p["key"] == key,
            "GPU 环境与验收记录不匹配",
        )
        hub.gpu_profile = p
    except (Problem, OSError) as e:
        hub.gpu_reason = str(e)


def driver_handles():
    # WSL nvidia-smi may omit Linux process IDs.
    for fd in Path("/proc").glob("[0-9]*/fd"):
        try:
            if fd.stat().st_uid != os.getuid():
                continue
            for link in fd.iterdir():
                with contextlib.suppress(OSError):
                    if link.readlink() == Path("/dev/dxg"):
                        yield int(fd.parent.name)
                        break
        except OSError:
            continue


def group_exists(group):
    if not group:
        return False
    if os.name=="nt":
        import psutil
        return psutil.pid_exists(group)
    try:
        os.killpg(group, 0)
        return True
    except ProcessLookupError:
        return False


@contextlib.contextmanager
def device_lock(path, cohort=None):
    """Only workers admitted to the same group by one scheduler can share a lock."""
    if os.name=="nt":
        from .win_sandbox import card_lock
        with card_lock(path,cohort):
            yield
        return
    with os.fdopen(
        os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "r+b"
    ) as guard:
        try:
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if not cohort:
                raise
            fcntl.flock(guard, fcntl.LOCK_SH | fcntl.LOCK_NB)
            require(guard.read(256) == cohort.encode("ascii"), "另一工作区正在使用显卡")
        else:
            if cohort:
                guard.truncate(0)
                guard.write(cohort.encode("ascii"))
                guard.flush()
                fcntl.flock(guard, fcntl.LOCK_SH | fcntl.LOCK_NB)
        yield


def known_handles(children):
    """A WSL handle must belong to a still-identifiable sandbox process group."""
    if os.name=="nt":
        for child in children:
            try:
                current=process(child["pid"])
            except ProcessLookupError:
                return False
            if not all(current[k]==child[k] for k in ("start","boot","group")):
                return False
        return True
    groups = set()
    for child in children:
        try:
            current = process(child["pid"])
        except (OSError, ValueError, IndexError):
            continue
        if current["state"] != "Z" and all(
            child[k] == current[k] for k in ("group", "start", "boot")
        ):
            groups.add(current["group"])
    for pid in driver_handles():
        try:
            if os.getpgid(pid) not in groups:
                return False
        except ProcessLookupError:
            continue
        except OSError:
            return False
    return True


def active_jobs(db):
    from .storage import Context

    return [
        Context.unpack(row)
        for row in db.execute("""SELECT * FROM objects WHERE kind='gpu_job'
            AND json_extract(data,'$.simulated')=0
            AND json_extract(data,'$.status')!='closed' ORDER BY rowid""")
    ]


def peer_child(store, db, job):
    """Reconstruct ownership after a scheduler restart, using the lease and boot ID."""
    from .storage import Context

    task = db.execute(
        "SELECT * FROM objects WHERE project=? AND id=? AND kind='task'",
        (job["project"], job["task"]),
    ).fetchone()
    if not task:
        return None
    t = Context.unpack(task)
    if (
        t["status"] != "running"
        or t.get("gpu_job") != job["id"]
        or t.get("cancel_requested")
    ):
        return None
    folder = store.project_dir(job["project"]) / "runs" / t["id"]
    try:
        owner = read(folder / "owner.json")
        child = owner["child"]
        if (
            owner["marker"] == t["lease"]
            and owned(owner, t["lease"])
            and child["group"] == child["pid"]
            and child["boot"] == boot()
            and group_exists(child["group"])
        ):
            return child
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return None


def capacity(hub, db, active):
    """Recheck on lease as well as selection. Never trust a stale or unowned holder."""
    peers = []
    for job in active:
        require(
            job.get("cohort")
            and job["status"] == "running"
            and job.get("baseline")
            and job["uuid"] == hub.gpu_profile["uuid"]
            and job["cohort"] == active[0]["cohort"],
            "等待独占任务结束或核实显卡释放",
        )
        child = peer_child(hub.store, db, job)
        require(child, "等待核实 GPU 执行器身份")
        peers.append(child)
    card = query()
    require(
        card["uuid"] == hub.gpu_profile["uuid"] and known_handles(peers),
        "显卡已变更或存在其他 GPU 进程",
    )
    # Do not subtract running allocations twice from the current free memory.
    # Reserve each declared peak plus context overhead against the initial free memory.
    baseline = active[0]["baseline"] if active else None
    headroom = card["free"]
    if active:
        headroom = min(
            headroom, baseline - sum(j["memory_mib"] + MARGIN for j in active)
        )
    return headroom, baseline, peers


def shareable(hub, t, r):
    return bool(
        r["purpose"] in ("inference", "evaluation")
        and not t.get("extension")
        and 0 < r["memory_mib"] <= hub.gpu_sharing["max_mib"]
    )


def can_join(hub, active, t, r):
    return not active or (
        shareable(hub, t, r)
        and len(active) < hub.gpu_sharing["max_jobs"]
        and (
            hub.gpu_sharing["same_idea"] or all(j["idea"] != t["idea"] for j in active)
        )
    )


def select(hub, db):
    if not hub.gpu_profile:
        return None
    last = db.execute("""SELECT json_extract(data,'$.idea') FROM objects WHERE kind='gpu_job'
        AND json_extract(data,'$.simulated')=0 AND json_extract(data,'$.status')='closed'
        ORDER BY rowid DESC LIMIT 1""").fetchone()
    pending = db.execute("""SELECT project,id FROM objects WHERE kind='task'
        AND json_extract(data,'$.status')='queued' AND json_extract(data,'$.device')='gpu'
        AND json_extract(data,'$.autonomous')=1 AND coalesce(json_extract(data,'$.legacy_hold'),0)=0
        ORDER BY rowid""").fetchall()
    if not pending:
        return None
    try:
        active = active_jobs(db)
        if len(active) >= hub.gpu_sharing["max_jobs"]:
            return None
        free, _, _ = capacity(hub, db, active)
    except Problem:
        return None
    fallback = None
    for pid, key in pending:
        c = hub.sysctx(db, pid)
        p = c.project()
        if p["paused"] or p["stopped"] or c.items("batch", status="active"):
            continue
        t = c.get(key, "task")
        r = c.get(t["round"], "round")
        from .autonomy import branch_state

        if branch_state(c, r) or c.items(
            "validation", idea=t["idea"], category="branch_stop", branch=r["branch"]
        ):
            continue
        try:
            hub.dispatch_check(c, t)
            budget = allowance(c, t, r, budget_only=True)
            if budget < 1:
                if account(c, t["idea"])["used"] >= 8:
                    notice(
                        c,
                        t["idea"],
                        "gpu.limit",
                        "本机验证额度已耗尽，仅保留 CPU 分析和交接",
                    )
                continue
        except (Problem, ValueError, OSError, KeyError) as e:
            if not isinstance(e, Problem):
                continue
            if t["reason"] != e.message:
                c.update(t, reason=e.message)
            continue
        # An eligible exclusive waiter is a barrier. Work arriving behind it cannot
        # keep a shared group open indefinitely, even when training needs more VRAM.
        exclusive = not shareable(hub, t, r)
        if active and exclusive:
            return fallback
        # Joining requires at least one full second *after* worker startup.
        if budget <= 1 and any(j["idea"] == t["idea"] for j in active):
            continue
        if not can_join(hub, active, t, r):
            continue
        if r["memory_mib"] + MARGIN > free:
            if time.time() - t["queued"] > 60:
                notice(c, t["idea"], "gpu.memory", "剩余显存不足，等待设备空闲")
            if exclusive:
                return fallback
            continue
        if exclusive:
            return fallback or key
        if not last or t["idea"] != last[0]:
            return key
        if not fallback:
            fallback = key
    return fallback


def allowance(c, t, r, at=None, *, budget_only=False):
    if t.get("extension"):
        d = c.get(t["extension"], "decision")
        src = c.get(d["subject"], "gpu_job")
        require(
            d["status"] == "approved"
            and d["type"] == "continuation"
            and d["idea"] == t["idea"]
            and src["task"] == t["resume_task"]
            and src["status"] == "closed"
            and src["checkpoint"] == d["details"]["checkpoint"]
            and not c.items("gpu_job", extension=d["id"]),
            "续训授权已用或不匹配",
        )
        return d["details"]["seconds"]
    if at is None:
        at = time.monotonic()
    balance = round(account(c, t["idea"], admission_at=at)["remaining"] * HOUR)
    spent, held = gpu_usage(c.items("gpu_job", round=r["id"]), admission_at=at)
    budget = max(0, min(balance, r["gpu_seconds"] - spent - held))
    return budget if budget_only else min(t["timeout"], budget)


def lease(hub, c, t, r):
    require(
        hub.gpu_profile and hub.gpu_profile["key"] == r["gpu_profile"],
        "GPU 运行环境已改变",
    )
    active = active_jobs(c.db)
    require(can_join(hub, active, t, r), "等待显卡调度或独占任务结束")
    free, baseline, peers = capacity(hub, c.db, active)
    require(free >= r["memory_mib"] + MARGIN, "剩余显存不足，等待设备空闲")
    at = time.monotonic()
    budget = allowance(c, t, r, at, budget_only=True)
    cap = min(t["timeout"], budget)
    require(cap >= 1, "本轮或本 Idea 额度用尽")
    overlap = any(j["idea"] == t["idea"] for j in active)
    require(not overlap or budget > 1, "剩余时间不足以启动共享任务")
    cohort = None
    if shareable(hub, t, r):
        cohort = active[0]["cohort"] if active else secrets.token_hex(16)
    window = r.get("evidence_policy", {})
    item = c.create(
        "gpu_job",
        dict(
            idea=t["idea"],
            task=t["id"],
            round=r["id"],
            kind_name=r["purpose"],
            status="reserved",
            simulated=False,
            charged=0,
            reserved=cap,
            seconds=cap,
            clock_start=at if overlap else None,
            elapsed=0,
            devices=[0],
            uuid=hub.gpu_profile["uuid"],
            mode="shared" if cohort else "exclusive",
            cohort=cohort,
            baseline=baseline,
            memory_mib=r["memory_mib"],
            extension=t.get("extension"),
            protocol=r["protocol"],
            checkpoint=None,
            window=window.get("window", 3),
            delta=window.get("delta", 0.001),
            metric=window.get("metric", "score"),
            higher=window.get("higher", True),
        ),
    )
    c.event(
        "gpu.reserved",
        t["id"],
        idea=t["idea"],
        seconds=cap,
        mode=item["mode"],
        memory_mib=r["memory_mib"],
        peers=len(peers),
    )
    return dict(
        id=item["id"],
        profile=hub.gpu_profile,
        seconds=cap,
        memory_mib=r["memory_mib"],
        cohort=cohort,
        baseline=baseline,
        peers=peers,
        join_until=at + budget if overlap else None,
        resume=t.get("resume_task"),
        checkpoint_sha=t.get("checkpoint_sha"),
        checkpoint_mib=r["checkpoint_mib"],
    )


def command(folder, job, slots, inputs, deadline):
    gpu = job["gpu"]
    p = gpu["profile"]
    base = sandbox(folder / "src", job["args"], job["timeout"], slots, inputs)
    runtime = Path(p["runtime"])
    cmd = base[: base.index("--")] + [
        "--dev-bind",
        "/dev/dxg",
        "/dev/dxg",
        "--ro-bind",
        p["drivers"],
        p["drivers"],
        "--ro-bind",
        str(runtime / "lib"),
        "/opt/runtime/lib",
        "--ro-bind",
        str(runtime / "bin/python3.10"),
        "/opt/runtime/bin/python3.10",
        "--size",
        "268435456",
        "--tmpfs",
        "/dev/shm",
    ]
    env = dict(
        LD_LIBRARY_PATH="/usr/lib/wsl/lib:/opt/runtime/lib",
        CUDA_VISIBLE_DEVICES="0",
        CUDA_CACHE_DISABLE="1",
        HOME="/tmp",
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        YANXU_GPU_MIB=str(gpu["memory_mib"]),
        YANXU_DEADLINE=str(deadline),
        YANXU_SAVE_AT=str(deadline - min(60, gpu["seconds"] * 0.15)),
        YANXU_CHECKPOINT="/output/best.pt",
        YANXU_HISTORY="/output/history.json",
    )
    if gpu.get("resume"):
        from .safety import digest_file

        src = folder.parent / gpu["resume"] / "output/best.pt"
        require(
            not src.is_symlink()
            and src.resolve() == src
            and digest_file(src) == gpu["checkpoint_sha"],
            "续训检查点已改变",
        )
        cmd += ["--ro-bind", str(src), "/resume/best.pt"]
        env["YANXU_RESUME"] = "/resume/best.pt"
    for k, v in env.items():
        cmd += ["--setenv", k, v]
    return cmd + [
        "--",
        "/usr/bin/prlimit",
        "--nproc=128",
        "--nofile=2048",
        "--core=0",
        "--fsize=" + str(gpu["checkpoint_mib"] * MIB),
        "--",
        "/opt/runtime/bin/python3.10",
        "-I",
        "-B",
        "-c",
        BOOTSTRAP,
        *job["args"],
    ]


def run(folder, job, result, owner, slots, inputs, out, err, stop_reason):
    gpu = job["gpu"]
    # worker runs under a cleared environment, obtain the home from the signed runtime.
    lock = Path(gpu["profile"]["runtime"]).parents[2] / ".yanxu-cuda.lock"
    with device_lock(lock, gpu.get("cohort")):
        require(profile()["key"] == gpu["profile"]["key"], "GPU 环境不匹配")
        card = query()
        require(
            card["uuid"] == gpu["profile"]["uuid"]
            and card["free"] >= gpu["memory_mib"] + MARGIN
            and known_handles(gpu.get("peers", [])),
            "显卡已占用",
        )
        begin = time.monotonic()
        duration = gpu["seconds"]
        if gpu.get("join_until"):
            duration = min(duration, gpu["join_until"] - begin)
            if duration < 1:
                result["reason"] = "gpu_expired"
                return
        deadline = begin + duration
        cmd = command(folder, job, slots, inputs, time.time() + duration)
        launch = dict(
            marker=job["marker"],
            start=begin,
            duration=duration,
            boot=boot(),
            at=time.time(),
            baseline=gpu.get("baseline") or card["free"],
        )
        atomic(folder / "gpu.json", launch)
        child = subprocess.Popen(
            cmd,
            pass_fds=tuple(fd for _, fd in slots)
            + tuple(fd for _, _, files in inputs for _, fd in files),
            cwd=folder,
            env={
                "PATH": "/usr/bin:/bin",
                "LANG": "C.UTF-8",
                "RESEARCH_JOB": job["marker"],
            },
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=err,
            start_new_session=True,
        )
        stop = None
        try:
            owner["child"] = process(child.pid)
            atomic(folder / "owner.json", owner)
            dying = None
            while child.poll() is None:
                clock = time.monotonic()
                if not stop:
                    stop = stop_reason()
                    if not stop and clock >= deadline - min(0.8, duration * 0.1):
                        stop = "timeout"
                    if stop:
                        dying = min(clock + 0.55, deadline - 0.18)
                        with contextlib.suppress(ProcessLookupError):
                            os.killpg(child.pid, signal.SIGTERM)
                if dying and clock >= dying:
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(child.pid, signal.SIGKILL)
                    child.wait(timeout=4)
                    break
                time.sleep(0.04)
        finally:
            # bwrap's leader may exit on SIGTERM before its CUDA process does.
            # The group belongs to this freshly spawned, private session only.
            with contextlib.suppress(ProcessLookupError):
                os.killpg(child.pid, signal.SIGKILL)
            if child.poll() is None:
                child.wait(timeout=5)
            until = time.monotonic() + 2
            while group_exists(child.pid) and time.monotonic() < until:
                time.sleep(0.01)
            elapsed = time.monotonic() - begin
            result.update(
                gpu_seconds=elapsed,
                group=child.pid,
                baseline=launch["baseline"],
                exit=child.returncode,
                reason=stop or ("completed" if child.returncode == 0 else "crash"),
            )


def release_verified(c, row, result, card):
    if os.name=="nt" and result.get("group") and not result.get("tree_released"):
        return False
    if card["uuid"] != row["uuid"] or group_exists(result.get("group")):
        return False
    children = []
    if row.get("cohort"):
        for other in active_jobs(c.db):
            if (
                other["id"] != row["id"]
                and other.get("cohort") == row["cohort"]
                and other["uuid"] == row["uuid"]
                and other["status"] == "running"
            ):
                child = peer_child(c.store, c.db, other)
                if child:
                    children.append(child)
    # Only the last worker checks return to the free-memory level before the group.
    baseline = row.get("baseline") or result.get("baseline", 0)
    return known_handles(children) and (
        bool(children) or card["free"] >= baseline - 512
    )


def progress(c, t, folder, result=None):
    row = c.get(t["gpu_job"], "gpu_job")
    if row["status"] == "closed":
        return True
    data = read(folder / "gpu.json") if (folder / "gpu.json").exists() else None
    if not data and not result:
        return False
    if data:
        require(data["marker"] == t["lease"], "设备回执无效")
    if not result and data["boot"] != boot():
        return False
    if result and data and "gpu_seconds" not in result:
        # before exec failure or missing completion must not release the device on an unverified result
        if (folder / "owner.json").exists() and read(folder / "owner.json").get(
            "child"
        ):
            return False
    elapsed = (
        result.get("gpu_seconds", 0)
        if result
        else max(0, time.monotonic() - data["start"])
    )
    used = math.ceil(elapsed)
    duration = data.get("duration", row["seconds"]) if data else row["seconds"]
    released = False
    if result:
        try:
            released = release_verified(c, row, result, query())
        except Problem:
            pass
    status = "closed" if released else "releasing" if result else "running"
    if status == row["status"] and row["charged"] == used:
        return released
    updated = c.update(
        row,
        status=status,
        baseline=row.get("baseline") or (data.get("baseline") if data else None),
        clock_start=data["start"] if data else None,
        seconds=math.ceil(duration),
        duration=duration,
        charged=used,
        reserved=0 if released else max(0, math.ceil(duration) - used),
        start=data["at"] if data else None,
        deadline=data["at"] + duration if data else None,
        released=time.time() if released else None,
        outcome=result["reason"] if result else None,
        elapsed=elapsed,
        overrun=max(0, elapsed - duration),
    )
    if row["status"] != status or row["charged"] // 15 != used // 15:
        c.event("gpu.progress", t["id"], idea=t["idea"], charged=used, status=status)
    usage = account(c, t["idea"])
    if usage["used"] >= 6.4:
        notice(c, t["idea"], "gpu.80", "本机 GPU 验证已使用 80%")
    if not released and result:
        notice(
            c,
            t["idea"],
            "gpu.releasing",
            "等待核实进程退出和显存释放，暂不派发新 GPU 任务。",
        )
    if released:
        c.event("gpu.released", t["id"], idea=t["idea"], charged=used, elapsed=elapsed)
        if updated["overrun"]:
            notice(
                c,
                t["idea"],
                "gpu.overrun",
                "设备退出超过截止时间，按实际占用计费。",
                overrun=updated["overrun"],
            )
    return released


def checkpoint(hub, c, t, r, folder):
    """Only the registered output slot can be a continuation input."""
    from .safety import digest_file
    from .validation_gpu import assess
    import json

    row = c.get(t["gpu_job"], "gpu_job")
    path = folder / "output/best.pt"
    log = folder / "output/history.json"
    if not path.is_file() or path.is_symlink() or not path.stat().st_size:
        if account(c, t["idea"])["remaining"] <= 0:
            notice(
                c,
                t["idea"],
                "gpu.result",
                "额度用尽，未登记训练检查点。汇总当前证据，不自动续训。",
            )
        return
    checksum = digest_file(path)
    row = c.update(
        row,
        checkpoint="best.pt",
        checkpoint_sha=checksum,
        checkpoint_bytes=path.stat().st_size,
    )
    if (
        not r.get("evidence_policy")
        or row["extension"]
        or t["status"] == "cancelled"
        or r.get("split_role") == "test"
        or account(c, t["idea"])["remaining"] > 0
    ):
        return
    try:
        require(
            log.is_file()
            and not log.is_symlink()
            and 0 < log.stat().st_size <= 1 << 20,
            "缺少验证记录",
        )
        report = json.loads(log.read_text(encoding="utf8"))
        label = report["best_checkpoint"]
        require(
            isinstance(label, str)
            and 0 < len(label) < 120
            and type(report["answered"]) is bool,
            "无效记录",
        )
        require(
            isinstance(report["history"], list)
            and all(
                isinstance(x, dict)
                and isinstance(x.get("checkpoint"), str)
                and 0 < len(x["checkpoint"]) < 120
                for x in report["history"]
            ),
            "无效历史",
        )
        require(
            all(
                isinstance(report.get(k), str) and 0 < len(report[k]) <= 700
                for k in ("gap", "benefit", "stop")
            ),
            "缺少续训证据",
        )
        require(
            type(report["extra"]) in (float, int)
            and math.isfinite(report["extra"])
            and 0 < report["extra"] <= t["timeout"] / 3600,
            "追加量超出本轮时限",
        )
        c.update(row, checkpoint=label)
        assess(
            hub,
            c,
            row["id"],
            report["history"],
            answered=t["goal_hit"] or report["answered"],
            extra=report["extra"],
            gap=report["gap"],
            benefit=report["benefit"],
            stop=report["stop"],
        )
    except (
        ValueError,
        OSError,
        TypeError,
        KeyError,
        Problem,
        ArithmeticError,
        RecursionError,
    ):
        notice(
            c,
            t["idea"],
            "gpu.result",
            "额度用尽，验证记录不足。保留检查点，不自动续训。",
        )


def continue_task(c, d, job):
    from .autonomy import auto_scope
    from .safety import digest_file

    source = c.get(job["task"], "task")
    auto_scope(c, c.get(source["round"], "round"))
    require(
        not c.items("task", extension=d["id"])
        and job.get("checkpoint_sha")
        and source["gpu_job"] == job["id"]
        and source["status"] in ("succeeded", "failed")
        and source["idea"] == d["idea"],
        "未核实原任务",
    )
    path = c.repo.root / "runs" / source["id"] / "output/best.pt"
    require(
        path.resolve() == path and digest_file(path) == job["checkpoint_sha"],
        "检查点已改变",
        "STALE_REVISION",
    )
    fields = {
        k: source[k]
        for k in (
            "idea",
            "variant",
            "dataset",
            "dataset_blob",
            "split",
            "protocol",
            "method",
            "weights",
            "assets",
            "environment",
            "seed",
            "device",
            "timeout",
            "signature",
            "evaluation_files",
            "input_refs",
            "output_files",
            "round",
            "commit",
            "command",
            "config",
            "priority",
            "depends",
            "phase",
            "grant_actor",
            "grant_binding",
            "stage",
            "name",
        )
    }
    t = c.create(
        "task",
        dict(
            **fields,
            autonomous=True,
            extension=d["id"],
            resume_task=source["id"],
            previous=source["id"],
            queued=time.time(),
            status="queued",
            reason="已获有限续训，等待重新调度",
            checkpoint_sha=job["checkpoint_sha"],
            attempt=source["attempt"] + 1,
            budget_at_enqueue=d["details"]["seconds"],
            dispatch_key=fingerprint([d["id"], job["checkpoint_sha"]]),
        ),
    )
    c.event("gpu.continuation_queued", t["id"], decision=d["id"], idea=d["idea"])
    return t
