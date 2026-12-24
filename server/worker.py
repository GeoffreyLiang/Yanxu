"""每个尝试的独立监护进程。只认本次启动标记和同一引导周期内的进程。"""

import contextlib
import datetime as dt
import json
import os
if os.name!="nt":
    import resource
import signal
import sys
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
    if os.name=="nt":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters") as k:
            return str(winreg.QueryValueEx(k,"BootId")[0])
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def process(pid):
    if os.name=="nt":
        import psutil
        try:
            p=psutil.Process(pid)
            return dict(pid=pid,group=pid,start=p.create_time(),boot=boot(),state=p.status())
        except psutil.Error as e:
            raise ProcessLookupError(pid) from e
    raw = Path("/proc", str(pid), "stat").read_text()
    s = raw.rsplit(")", 1)[1].split()
    return {"pid": pid, "group": int(s[2]), "start": s[19], "boot": boot(), "state": s[0]}


def owned(record, marker):
    try:
        p = process(record["pid"])
        if p["state"] == "Z" or any(record[k] != p[k] for k in ("pid", "start", "boot", "group")):
            return False
        if os.name=="nt":
            import psutil
            try:
                return psutil.Process(p["pid"]).environ().get("RESEARCH_JOB")==marker
            except psutil.Error:
                return False
        environ = Path("/proc", str(p["pid"]), "environ").read_bytes().split(b"\0")
        return ("RESEARCH_JOB=" + marker).encode() in environ
    except (OSError, KeyError, ValueError, IndexError):
        return False


def sandbox(root, args, timeout, slots=(), inputs=(), *, host_cpu=None):
    if host_cpu is not None:
        # Use the host scheduler and affinity. Namespaces only restrict files, devices and network.
        base=sandbox(root,args,timeout,slots,inputs)
        cmd=base[:base.index("--")]
        cmd[cmd.index("--size")+1]=str(10<<30)
        cmd.extend(["--size",str(1<<30),"--tmpfs","/dev/shm","--setenv","HOME","/tmp"])
        python="/usr/bin/python3"
        if host_cpu.get("prefix"):
            prefix=Path(host_cpu["prefix"])
            exe=prefix/"bin/python3.10"
            if not exe.is_file() or not exe.resolve().is_relative_to(prefix) or (prefix/"lib").is_symlink():
                raise ValueError("invalid scientific runtime")
            python="/opt/research/bin/python3.10"
            cmd.extend(["--ro-bind",str(prefix/"lib"),"/opt/research/lib",
                        "--ro-bind",str(exe),python,
                        "--setenv","LD_LIBRARY_PATH","/opt/research/lib",
                        "--setenv","PATH","/opt/research/bin:/usr/bin:/bin"])
        # Wall time is enforced by guard(). No cumulative CPU-time or virtual-address cap.
        return cmd+["--","/usr/bin/prlimit","--core=0","--fsize="+str(host_cpu["file_bytes"]),
                    "--",python,"-B","-s",*args]
    # 只有获批的文件描述符可以写入宿主。模型看不到宿主路径或同组其他版本。
    outputs = []
    if slots:
        outputs = ["--dir", "/output", "--setenv", "YANXU_OUTPUT_DIR", "/output"]
        for name, fd in slots:
            outputs.extend(["--bind", "/proc/self/fd/" + str(fd), "/output/" + name])
    mounts = []
    for mode, path, files in inputs:
        mounts.extend(["--setenv", "YANXU_" + mode.upper(), path])
        for name, fd in files:
            mounts.extend(["--ro-bind", "/proc/self/fd/" + str(fd), "/inputs/" + mode + "/" + name])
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
        *mounts,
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


@contextlib.contextmanager
def input_slots(job, folder, stop_reason):
    if not job.get("input_refs"):
        yield []
        return
    import sqlite3
    import hashlib

    # worker 以 -I 运行；仅引入本程序目录，不加载研究项目中的模块。
    if __name__ == "__main__":
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from server.local_imports import CHUNK, block_at, check_reference, reference_fd
    from server.storage import Context
    from server.rules import require

    db_path = folder.parents[3] / "state/hub.db"
    inputs = []
    with contextlib.ExitStack() as stack:
        with contextlib.closing(sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            c = Context(None, db, folder.parents[1].name, {"actor": "worker"}, "read")
            entries = []
            for mode, expected in job["input_refs"].items():
                row = c.get(expected["id"], "local_import")
                require(check_reference(c, row, job["idea"], mode) == expected, "输入版本不符")
                entries.append((mode, row))
        for mode, row in entries:
            files = []
            for meta in row["verified"]["files"]:
                if meta["excluded"]:
                    continue
                fd = stack.enter_context(reference_fd(row, meta))
                sha = hashlib.sha256()
                for start in range(0, meta["bytes"], CHUNK):
                    require(not stop_reason(), "授权已结束")
                    sha.update(block_at(fd, meta, start))
                require(sha.hexdigest() == meta["sha256"], "只读文件已变化")
                files.append((meta["path"], fd))
            path = "/inputs/" + mode
            if row["manifest"]["source_kind"] == "file":
                path += "/" + files[0][0]
            inputs.append((mode, path, files))
        yield inputs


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
    checking = False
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
        checking = True
        with (
            (folder / "stdout").open("xb") as out,
            (folder / "stderr").open("xb") as err,
            output_slots(job) as slots,
            input_slots(job, folder, stop_reason) as inputs,
        ):
            checking = False
            reason = stop_reason()
            if reason:
                result["reason"] = reason
                return
            if job.get("gpu"):
                if __name__=="__main__":
                    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
                from server.gpu_live import run
                run(folder,job,result,owner,slots,inputs,out,err,stop_reason)
                return
            child = subprocess.Popen(
                sandbox(folder / "src", job["args"], job["timeout"], slots, inputs,host_cpu=job.get("host_cpu")),
                pass_fds=tuple(fd for _, fd in slots)
                + tuple(fd for _, _, files in inputs for _, fd in files),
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
            suspended=False
            while child.poll() is None:
                reason = stop_reason()
                hold=not reason and bool(read(folder/"go.json").get("pause"))
                if suspended!=hold and owned(owner.get("child",{}),marker) and child.pid==owner["child"]["group"]:
                    os.killpg(child.pid,signal.SIGSTOP if hold else signal.SIGCONT)
                    suspended=hold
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
            checking = True
    except Exception as ex:
        result["reason"] = "environment"
        if job.get("input_refs") and checking:
            result["reason"] = stop_reason() or "input_changed"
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
