"""Windows supervisor for a single Yanxu run. Untrusted Python executes in an AppContainer."""

import contextlib
import hashlib
import os
import shutil
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from server import gpu_live
from server.local_imports import check_reference, reference_fd
from server.rules import require
from server.win_sandbox import Container, container_sid, grant, identity, runtime_env
from server.safety import relative_file, digest_file
from server.storage import Context
from server.worker import atomic, read, utc, boot, process

INIT = """import sys,os,runpy
from pathlib import Path
Path(os.environ['TEMP']).mkdir(exist_ok=True,parents=True)
sys.path.insert(0,os.getcwd())
sys.argv=sys.argv[1:]
"""
RUN = """runpy.run_path(sys.argv[0],run_name='__main__')
"""
CUDA = gpu_live.BOOTSTRAP.replace(
    "sys.path.insert(0,'/src')", "sys.path.insert(0,os.getcwd())"
)
MIB = 1 << 20


def stage_inputs(folder, job, stop, area, env):
    """Read each registered Windows handle only once. No ACL changes or links to original data."""
    if not job.get("input_refs"):
        return
    root = folder.parents[3]
    with contextlib.closing(
        sqlite3.connect((root / "state/hub.db").as_uri() + "?mode=ro", uri=True)
    ) as db:
        db.row_factory = sqlite3.Row
        c = Context(None, db, folder.parents[1].name, {"actor": "worker"}, "input")
        for mode, expected in job["input_refs"].items():
            row = c.get(expected["id"], "local_import")
            require(
                check_reference(c, row, job["idea"], mode) == expected, "引用已变动"
            )
            base = area / mode
            for meta in row["verified"]["files"]:
                if meta["excluded"]:
                    continue
                dest = base / relative_file(meta["path"])
                dest.parent.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256()
                with reference_fd(row, meta) as fd, dest.open("xb") as out:
                    while data := os.read(fd, 4 * MIB):
                        require(not stop(), "作业已停止")
                        out.write(data)
                        digest.update(data)
                require(digest.hexdigest() == meta["sha256"], "只读原始文件内容已变化")
            env["YANXU_" + mode.upper()] = str(
                dest if expected["kind"] == "file" else base
            )


def output_grants(job, folder, sid, env):
    if not job.get("output"):
        return []
    path = Path(job["output"])
    require(
        path == path.resolve()
        and path.is_relative_to(folder.parents[1])
        and path.name == "output"
        and path.is_dir(),
        "输出路径无效",
    )
    files = []
    grant(path, sid)
    for name in job["files"]:
        require(relative_file(name) == name and "/" not in name, "无效输出文件名")
        f = path / name
        f.touch(exist_ok=False)
        grant(f, sid, write=True)
        files.append(f)
    env["YANXU_OUTPUT_DIR"] = str(path)
    return files


def check_disk(folder, limit, outputs, reserve):
    return (
        shutil.disk_usage(folder).free <= reserve + (4 << 20)
        or any(
            (folder / name).stat().st_size > (16 << 20) for name in ("stdout", "stderr")
        )
    ) or any(f.stat().st_size > limit for f in outputs if f.exists())


def execute(folder, job, owner, result, stop, env, files, out, err):
    gpu = job.get("gpu")
    runtime = Path(job["windows"]["runtime"])
    limit = job.get("host_cpu", {}).get("file_bytes", 1 << 20)
    guard = contextlib.nullcontext()
    if gpu:
        guard = gpu_live.device_lock(
            runtime.parents[1] / ".gpu-native.lock", gpu.get("cohort")
        )
        limit = gpu["checkpoint_mib"] * MIB
    with guard:
        if gpu:
            require(
                gpu_live.profile(runtime)["key"] == gpu["profile"]["key"],
                "GPU 运行库变化",
            )
            card = gpu_live.query()
            require(
                card["uuid"] == gpu["profile"]["uuid"]
                and card["free"] >= gpu["memory_mib"] + gpu_live.MARGIN,
                "GPU 显存不足",
            )
        if why := stop():
            result["reason"] = why
            return
        started = time.monotonic()
        duration = job["timeout"]
        if gpu:
            duration = gpu["seconds"]
            if gpu.get("join_until"):
                duration = min(duration, gpu["join_until"] - started)
                if duration < 1:
                    result["reason"] = "gpu_expired"
                    return
            at = time.time()
            baseline = gpu.get("baseline") or card["free"]
            env.update(
                YANXU_GPU_MIB=str(gpu["memory_mib"]),
                YANXU_DEADLINE=str(at + duration),
                YANXU_SAVE_AT=str(at + duration - min(60, duration * 0.15)),
                YANXU_CHECKPOINT=str(folder / "output/best.pt"),
                YANXU_HISTORY=str(folder / "output/history.json"),
                OMP_NUM_THREADS="1",
                OPENBLAS_NUM_THREADS="1",
            )
            atomic(
                folder / "gpu.json",
                dict(
                    marker=job["marker"],
                    start=started,
                    duration=duration,
                    boot=boot(),
                    at=at,
                    baseline=baseline,
                ),
            )
        code = INIT + RUN if not gpu else INIT.split("sys.path.insert")[0] + CUDA
        argv = [
            runtime / "python.exe",
            "-I",
            "-B",
            "-X",
            "utf8",
            "-c",
            code,
            *job["args"],
        ]
        child = Container(identity(folder), argv, folder / "src", env, out, err)
        why = ""
        suspended = False
        next_check = 0
        try:
            with contextlib.suppress(ProcessLookupError):
                owner["child"] = process(child.pid)
            atomic(folder / "owner.json", owner)
            while child.poll() is None:
                clock = time.monotonic()
                why = stop()
                if not why and clock >= started + duration - (
                    min(0.5, duration * 0.1) if gpu else 0
                ):
                    why = "timeout"
                if not why and clock >= next_check:
                    if check_disk(folder, limit, files, job["windows"]["reserve"]):
                        why = "disk"
                    next_check = clock + 0.2
                if why:
                    break
                if not gpu:
                    pause = bool(read(folder / "go.json").get("pause"))
                    if suspended != pause:
                        child.suspend(pause)
                        suspended = pause
                time.sleep(0.04)
            result["exit"] = child.poll()
            if not why and check_disk(folder, limit, files, job["windows"]["reserve"]):
                why = "disk"
            stats = child.accounting()
            result["cpu_seconds"] = (
                stats["TotalUserTime"] + stats["TotalKernelTime"]
            ) / 1e7
            result["peak_kib"] = child.peak_kib()
            result["reason"] = why or ("completed" if result["exit"] == 0 else "crash")
        finally:
            child.close()
            result.update(group=child.pid, tree_released=True)
            if gpu:
                result.update(gpu_seconds=time.monotonic() - started, baseline=baseline)


def guard(folder):
    marker = os.environ["RESEARCH_JOB"]
    job = read(folder / "job.json")
    require(
        job["marker"] == marker and folder.parents[3] == Path(job["windows"]["root"]),
        "无效执行目录",
    )
    owner = dict(process(os.getpid()), marker=marker)
    atomic(folder / "owner.json", owner)
    result = dict(
        marker=marker, started=utc(), exit=None, reason="environment", seconds=0
    )
    start = time.monotonic()

    def stop():
        if (folder / "stop").exists():
            return "cancelled"
        if time.monotonic() - start >= job["timeout"] and not job.get("gpu"):
            return "timeout"
        if (folder / "go.json").exists():
            go = read(folder / "go.json")
            if go["marker"] != marker or go["until"] <= time.time():
                return "expired"
        if shutil.disk_usage(folder).free < job["windows"]["reserve"] + (4 << 20):
            return "disk"
        return ""

    checking = False
    try:
        while not (folder / "go.json").is_file():
            if stop() or time.monotonic() - start > 20:
                result["reason"] = stop() or "cancelled"
                return
            time.sleep(0.04)
        with (
            (folder / "stdout").open("xb") as out,
            (folder / "stderr").open("xb") as err,
            tempfile.TemporaryDirectory(dir=folder, prefix="input-") as inputs,
            tempfile.TemporaryDirectory(dir=folder, prefix="scratch-") as scratch,
            container_sid(identity(folder)) as (_, sid),
        ):
            runtime = Path(job["windows"]["runtime"])
            env = runtime_env(runtime, Path(scratch), bool(job.get("gpu")))
            area = Path(inputs)
            checking = True
            stage_inputs(folder, job, stop, area, env)
            gpu = job.get("gpu")
            if gpu and gpu.get("resume"):
                src = folder.parent / gpu["resume"] / "output/best.pt"
                require(
                    src.resolve() == src and src.is_relative_to(folder.parent),
                    "续训路径无效",
                )
                dest = area / "best.pt"
                shutil.copyfile(src, dest)
                require(digest_file(dest) == gpu["checkpoint_sha"], "检查点已变化")
                env["YANXU_RESUME"] = str(dest)
            checking = False
            grant(area, sid)
            grant(folder / "src", sid)
            grant(Path(scratch), sid, write=True)
            files = output_grants(job, folder, sid, env)
            execute(folder, job, owner, result, stop, env, files, out, err)
    except Exception as ex:
        result["reason"] = stop() or ("input_changed" if checking else "environment")
        result["error"] = type(ex).__name__ + ":" + str(getattr(ex, "winerror", ""))
        with (folder / "stderr").open("ab") as f:
            f.write(("\nWindows " + result["reason"] + " " + result["error"]).encode())
    finally:
        result.update(finished=utc(), seconds=round(time.monotonic() - start, 4))
        atomic(folder / "result.json", result)


if __name__ == "__main__":
    guard(Path.cwd())
