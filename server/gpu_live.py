"""Single WSL GPU executor. No model command can select a host executable or another device."""

import contextlib
import fcntl
import math
import os
import time
import signal
import subprocess
from pathlib import Path
from .rules import require, fingerprint, Problem
from .worker import sandbox, atomic, process, read, boot
from .meter import account, HOUR
from .autonomy import notice

SMI = "/usr/lib/wsl/lib/nvidia-smi"
MIB = 1 << 20
MARGIN = 1024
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


def profile():
    card = query()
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
            [card["uuid"], card["driver"], str(runtime), str(drivers[0]), signatures, "yx-cuda-v1"]
        ),
    )


def configure(hub, key):
    if not key:
        return
    try:
        p = profile()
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
    try:
        os.killpg(group, 0)
        return True
    except ProcessLookupError:
        return False


def select(hub, db):
    if not hub.gpu_profile:
        return None
    # Order across projects. Keep the GPU occupied until a checked release, including unknown results.
    if db.execute("""SELECT 1 FROM objects WHERE kind='gpu_job' AND json_extract(data,'$.simulated')=0
        AND json_extract(data,'$.status')!='closed' LIMIT 1""").fetchone():
        return None
    last = db.execute("""SELECT json_extract(data,'$.idea') FROM objects WHERE kind='gpu_job'
        AND json_extract(data,'$.simulated')=0 AND json_extract(data,'$.status')='closed'
        ORDER BY rowid DESC LIMIT 1""").fetchone()
    pending = db.execute("""SELECT project,id FROM objects WHERE kind='task'
        AND json_extract(data,'$.status')='queued' AND json_extract(data,'$.device')='gpu'
        AND json_extract(data,'$.autonomous')=1 ORDER BY rowid""").fetchall()
    if not pending:
        return None
    try:
        card = query()
        if (
            card["uuid"] != hub.gpu_profile["uuid"]
            or next(driver_handles(), None) is not None
        ):
            return None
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
            seconds = allowance(c, t, r)
            if seconds < 1:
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
        if r["memory_mib"] + MARGIN > card["free"]:
            if time.time() - t["queued"] > 60:
                notice(c, t["idea"], "gpu.memory", "剩余显存不足，等待设备空闲")
            continue
        if not last or t["idea"] != last[0]:
            return key
        if not fallback:
            fallback = key
    return fallback


def allowance(c, t, r):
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
    balance = round(account(c, t["idea"])["remaining"] * HOUR)
    spent = sum(
        x["charged"]
        for x in c.items("gpu_job", round=r["id"])
        if not x.get("extension")
    )
    return max(0, min(balance, t["timeout"], r["gpu_seconds"] - spent))


def lease(hub, c, t, r):
    require(
        hub.gpu_profile and hub.gpu_profile["key"] == r["gpu_profile"],
        "GPU 运行环境已改变",
    )
    require(
        not c.db.execute(
            "SELECT 1 FROM objects WHERE kind='gpu_job' AND json_extract(data,'$.simulated')=0 AND json_extract(data,'$.status')!='closed'"
        ).fetchone(),
        "等待确认设备释放",
    )
    cap = allowance(c, t, r)
    require(cap >= 1, "本轮或本 Idea 额度用尽")
    card = query()
    require(
        card["uuid"] == hub.gpu_profile["uuid"]
        and card["free"] >= r["memory_mib"] + MARGIN,
        "显卡不可用",
    )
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
            devices=[0],
            uuid=card["uuid"],
            extension=t.get("extension"),
            protocol=r["protocol"],
            checkpoint=None,
            window=window.get("window", 3),
            delta=window.get("delta", 0.001),
            metric=window.get("metric", "score"),
            higher=window.get("higher", True),
        ),
    )
    c.event("gpu.reserved", t["id"], idea=t["idea"], seconds=cap)
    return dict(
        id=item["id"],
        profile=hub.gpu_profile,
        seconds=cap,
        memory_mib=r["memory_mib"],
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
    lock = Path.home() / ".yanxu-cuda.lock"
    with os.fdopen(
        os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "w"
    ) as guard:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(profile()["key"] == gpu["profile"]["key"], "GPU 环境不匹配")
        card = query()
        require(
            card["free"] >= gpu["memory_mib"] + MARGIN
            and next(driver_handles(), None) is None,
            "显卡已占用",
        )
        begin = time.monotonic()
        duration = gpu["seconds"]
        deadline = begin + duration
        cmd = command(folder, job, slots, inputs, time.time() + duration)
        launch = dict(
            marker=job["marker"],
            start=begin,
            boot=boot(),
            at=time.time(),
            baseline=card["free"],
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
            if child.poll() is None:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
                child.wait(timeout=5)
            elapsed = time.monotonic() - begin
            result.update(
                gpu_seconds=elapsed,
                group=child.pid,
                baseline=card["free"],
                exit=child.returncode,
                reason=stop or ("completed" if child.returncode == 0 else "crash"),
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
    released = False
    if result:
        try:
            card = query()
            released = (
                card["uuid"] == row["uuid"]
                and not group_exists(result.get("group"))
                and next(driver_handles(), None) is None
                and card["free"] >= result.get("baseline", 0) - 512
            )
        except Problem:
            pass
    status = "closed" if released else "releasing" if result else "running"
    if status == row["status"] and row["charged"] == used:
        return released
    updated = c.update(
        row,
        status=status,
        charged=used,
        reserved=0 if released else max(0, row["seconds"] - used),
        start=data["at"] if data else None,
        deadline=data["at"] + row["seconds"] if data else None,
        released=time.time() if released else None,
        outcome=result["reason"] if result else None,
        elapsed=elapsed,
        overrun=max(0, elapsed - row["seconds"]),
    )
    if row["status"] != status or row["charged"] // 15 != used // 15:
        c.event("gpu.progress", t["id"], idea=t["idea"], charged=used, status=status)
    usage = account(c, t["idea"])
    if usage["used"] >= 6.4:
        notice(c, t["idea"], "gpu.80", "本机 GPU 验证已使用 80%")
    if not released and result:
        notice(
            c, t["idea"], "gpu.releasing", "等待确认进程退出和显存释放，暂不切换 Idea。"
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
