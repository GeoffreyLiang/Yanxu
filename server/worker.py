"""每个尝试的独立监护进程。只认本次启动标记和同一引导周期内的进程。"""

import contextlib
import datetime as dt
import json
import os
import resource
import signal
import subprocess
import time
from pathlib import Path


def atomic(path, data):
    tmp = path.with_name("." + path.name + "." + str(os.getpid()) + ".tmp")
    with tmp.open("w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def read(path):
    with path.open(encoding="utf8") as f:
        return json.load(f)


def boot():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def process(pid):
    raw = Path("/proc", str(pid), "stat").read_text()
    s = raw.rsplit(")", 1)[1].split()
    return {"pid": pid, "group": int(s[2]), "start": s[19], "boot": boot(), "state": s[0]}


def owned(record, marker):
    try:
        p = process(record["pid"])
        if p["state"] == "Z" or any(record[k] != p[k] for k in ("pid", "start", "boot", "group")):
            return False
        environ = Path("/proc", str(p["pid"]), "environ").read_bytes().split(b"\0")
        return ("RESEARCH_JOB=" + marker).encode() in environ
    except (OSError, KeyError, ValueError, IndexError):
        return False


def sandbox(root, args, timeout, slots=()):
    # 只有获批的文件描述符可以写入宿主。模型看不到宿主路径或同组其他版本。
    outputs = []
    if slots:
        outputs = ["--dir", "/output", "--setenv", "YANXU_OUTPUT_DIR", "/output"]
        for name, fd in slots:
            outputs.extend(["--bind", "/proc/self/fd/" + str(fd), "/output/" + name])
    return [
        "/usr/bin/bwrap",
        "--die-with-parent",
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--ro-bind",
        "/usr/bin",
        "/usr/bin",
        "--ro-bind",
        "/usr/lib",
        "/usr/lib",
        "--ro-bind",
        "/usr/lib64",
        "/usr/lib64",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib64",
        "/lib64",
        "--symlink",
        "usr/bin",
        "/bin",
        "--dev",
        "/dev",
        "--proc",
        "/proc",
        "--size",
        "33554432",
        "--tmpfs",
        "/tmp",
        "--ro-bind",
        str(root),
        "/src",
        "--chdir",
        "/src",
        "--clearenv",
        "--setenv",
        "HOME",
        "/tmp",
        "--setenv",
        "PATH",
        "/usr/bin:/bin",
        "--setenv",
        "CUDA_VISIBLE_DEVICES",
        "",
        "--setenv",
        "PYTHONHASHSEED",
        "0",
        *outputs,
        "--",
        "/usr/bin/prlimit",
        "--cpu=" + str(timeout + 1),
        "--nproc=32",
        "--nofile=128",
        "--as=536870912",
        "--fsize=1048576",
        "--core=0",
        "--",
        "/usr/bin/python3",
        "-B",
        "-s",
        *args,
    ]


@contextlib.contextmanager
def output_slots(job):
    with contextlib.ExitStack() as stack:
        slots = []
        if job.get("files"):
            root = os.open(job["output"], os.O_NOFOLLOW | os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, root)
            for name in job["files"]:
                if not name or "/" in name or name.startswith("."):
                    raise ValueError("invalid evaluation filename")
                fd = os.open(
                    name, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600, dir_fd=root
                )
                stack.callback(os.close, fd)
                slots.append((name, fd))
        yield slots


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


def guard(folder):
    marker = os.environ.get("RESEARCH_JOB", "")
    job = read(folder / "job.json")
    if not marker or job["marker"] != marker or os.getpgrp() != os.getpid():
        raise ValueError("worker identity")
    begin = time.monotonic()
    owner = process(os.getpid())
    owner["marker"] = marker
    atomic(folder / "owner.json", owner)
    result = {"marker": marker, "exit": None, "started": utc(), "reason": "boot", "seconds": 0}
    child = None
    try:
        while not (folder / "go.json").is_file():
            if (folder / "stop").exists() or time.monotonic() - begin > 15:
                result["reason"] = "cancelled"
                return
            time.sleep(0.03)

        def stop_reason():
            if (folder / "stop").exists():
                return "cancelled"
            go = read(folder / "go.json")
            if go["marker"] != marker or go["until"] <= time.time():
                return "expired"
            if time.monotonic() - begin >= job["timeout"]:
                return "timeout"
            return ""

        reason = stop_reason()
        if reason:
            result["reason"] = reason
            return
        with (
            (folder / "stdout").open("xb") as out,
            (folder / "stderr").open("xb") as err,
            output_slots(job) as slots,
        ):
            child = subprocess.Popen(
                sandbox(folder / "src", job["args"], job["timeout"], slots),
                pass_fds=tuple(fd for _, fd in slots),
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                cwd=folder,
                env={"RESEARCH_JOB": marker, "LANG": "C.UTF-8", "PATH": "/usr/bin:/bin"},
                start_new_session=True,
                close_fds=True,
            )
            try:
                owner["child"] = process(child.pid)
            except OSError:
                pass
            atomic(folder / "owner.json", owner)
            while child.poll() is None:
                reason = stop_reason()
                if reason:
                    if (
                        owned(owner.get("child", {}), marker)
                        and child.pid == owner["child"]["group"]
                    ):
                        try:
                            os.killpg(child.pid, signal.SIGTERM)
                        except ProcessLookupError:
                            pass
                    try:
                        child.wait(1.5)
                    except subprocess.TimeoutExpired:
                        if (
                            owned(owner.get("child", {}), marker)
                            and child.pid == owner["child"]["group"]
                        ):
                            os.killpg(child.pid, signal.SIGKILL)
                        child.wait(2)
                    break
                time.sleep(0.05)
            code = child.wait()
            result["exit"] = code
            result["reason"] = reason or ("completed" if code == 0 else "crash")
    except Exception as ex:
        result["reason"] = "environment"
        result["error"] = type(ex).__name__
    finally:
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(2)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        result["finished"] = utc()
        result["seconds"] = round(time.monotonic() - begin, 4)
        result["cpu_seconds"] = round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime, 4)
        result["peak_kib"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss or None
        atomic(folder / "result.json", result)


if __name__ == "__main__":
    guard(Path.cwd())
