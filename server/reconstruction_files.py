"""只按服务生成的项目和版本 ID 定位文件。登记和删除都不跟随链接。"""

import contextlib
import hashlib
import json
import os
import stat
from pathlib import Path

from .gitstore import ident
from .output_contract import MAX_FILES, MAX_RECEIPT, evaluation_file, identity, measure
from .rules import Problem, fingerprint, require, serial


def relative(pid, key):
    return Path("projects", ident(pid), "reconstructions", ident(key))


def allocate(store, pid, key, *, external=True):
    project = store.project_dir(pid)
    area = project / "reconstructions"
    area.mkdir(mode=0o700, exist_ok=True)
    require(
        not area.is_symlink() and area.resolve().parent == project, "结果目录越界", "SCOPE_DENIED"
    )
    root = area / ident(key)
    root.mkdir(mode=0o700)
    (root / "output").mkdir(mode=0o700)
    if external:
        with (root / "request.json").open("x", encoding="utf8") as f:
            f.write(serial({"format": "yanxu-reconstruction-v1", "id": key}))


@contextlib.contextmanager
def directory(root, *parts):
    """逐层打开目录描述符。即使上层目录被替换，后续操作仍在原目录内。"""
    if os.name=="nt":
        from .win_files import directory as win_dir
        with win_dir(root,*parts) as handle:
            yield handle
        return
    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    fd = os.dup(root) if isinstance(root, int) else os.open(root, flags)
    try:
        dev = os.fstat(fd).st_dev
        for name in parts:
            child = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = child
            require(os.fstat(fd).st_dev == dev, "结果目录包含其他挂载点", "SCOPE_DENIED")
        yield fd
    finally:
        os.close(fd)


def _open(folder, name):
    if os.name=="nt":
        from .win_files import regular, piece
        return os.fdopen(regular(folder/piece(name)),"rb")
    info = os.stat(name, dir_fd=folder, follow_symlinks=False)
    identity(info)
    require(info.st_dev == os.fstat(folder).st_dev, "结果文件越界", "SCOPE_DENIED")
    return os.fdopen(
        os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder), "rb"
    )


def _check_file(folder, name, file, claimed=False):
    with _open(folder, name) as f:
        before = identity(os.fstat(f.fileno()))
        if "stamp" in file:
            # 文件在本次清理中改名时 ctime 会变化，但 inode、大小和 mtime 不变。
            fields = 4 if claimed else 5
            require(
                list(before[:fields]) == file["stamp"][:fields],
                "同名文件在登记后被替换或修改",
                "STALE_REVISION",
            )
        require(
            file["bytes"] == before[2] and measure(f)["sha256"] == file["sha256"],
            "文件内容与成功清单不一致",
            "STALE_REVISION",
        )
        return before


def _stat(parent,name):
    if os.name=="nt":
        from .win_files import info
        return info(parent,name)
    return os.stat(name,dir_fd=parent,follow_symlinks=False)


def _exists(parent, name):
    try:
        _stat(parent,name)
        return True
    except FileNotFoundError:
        return False


def _claim(file):
    # 重启后仍可核对中断时移到版本私有区的那一个文件。
    return "retiring_" + fingerprint(file)


def check_manifest(root, files, *, incoming=False, resume=False):
    require(isinstance(files, list) and 0 < len(files) <= MAX_FILES, "缺少有效的评价文件")
    stamps = {}
    for file in files:
        require(
            isinstance(file, dict)
            and set(file)
            == ({"path", "bytes", "sha256"} if incoming else {"path", "bytes", "sha256", "stamp"})
            and evaluation_file(file.get("path"))
            and type(file.get("bytes")) is int
            and file["path"] not in stamps,
            "评价文件类型、名称或清单无效",
            "SCOPE_DENIED",
        )
        path = file["path"]
        *sub, name = path.split("/")
        with directory(root, "output", *sub) as parent:
            if resume and _exists(root, _claim(file)):
                stamps[path] = _check_file(root, _claim(file), file, claimed=True)
            elif resume and not _exists(parent, name):
                # 只对已提交删除意图的旧版允许此情况。新版文件永远须存在。
                stamps[path] = None
            else:
                stamps[path] = _check_file(parent, name, file)
                if incoming:
                    file["stamp"] = list(stamps[path])
    return stamps


def collect_task(store, pid, key, names):
    files = []
    with directory(store.root, *relative(pid, key).parts, "output") as parent:
        for name in names:
            require(evaluation_file(name) and "/" not in name, "受管结果名称异常")
            with _open(parent, name) as f:
                stamp = identity(os.fstat(f.fileno()))
                require(stamp[2] <= ((10 << 30) if getattr(store,"autonomous",False) else (1 << 20)), "CPU 结果超过单文件上限")
                files.append({"path": name, **measure(f), "stamp": list(stamp)})
    return files


def collect(store, pid, key):
    with directory(store.root, *relative(pid, key).parts) as root:
        try:
            stream = _open(root, "completed.json")
        except FileNotFoundError:
            return None
        with stream:
            require(os.fstat(stream.fileno()).st_size <= MAX_RECEIPT, "回执过大")
            data = json.loads(stream.read(MAX_RECEIPT + 1))
        require(
            isinstance(data, dict) and data.get("id") == key and type(data.get("exit")) is int,
            "回执与本版不匹配",
        )
        require(data["exit"] == 0, f"模型运行或文件登记失败，退出码 {data['exit']}")
        files = data.get("files")
        check_manifest(root, files, incoming=True)
        return files


def _same(parent, name, stamp):
    if os.name=="nt":
        # Windows path.stat() and fstat() report different ctime semantics.
        with _open(parent,name) as stream:
            actual=identity(os.fstat(stream.fileno()))
    else:
        actual = identity(_stat(parent,name))
    require(actual == stamp, "文件在复核后发生变化，已停止清理", "STALE_REVISION")


def image_bytes(c, key, index):
    c.require_human()
    row = c.get(key, "reconstruction")
    require(row["status"] in ("ready", "current", "blocked"), "该版本当前不可预览", "NOT_FOUND")
    manifest = c.get(row["manifest"], "reconstruction_manifest")
    require(manifest["version"] == key and 0 <= index < len(manifest["files"]), "没有此结果文件")
    item = manifest["files"][index]
    mimes = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}
    mime = mimes.get(item["path"].split(".")[-1].lower())
    require(
        mime and item["bytes"] <= 16 << 20 and evaluation_file(item["path"]),
        "请在本机打开此文件",
    )
    *sub, name = item["path"].split("/")
    with directory(c.store.root, *relative(c.pid, key).parts, "output", *sub) as parent:
        with _open(parent, name) as stream:
            data = stream.read(item["bytes"] + 1)
    require(
        hashlib.sha256(data).hexdigest() == item["sha256"], "图片在登记后发生变化", "STALE_REVISION"
    )
    return data, mime


def retire(store, pid, versions, before_delete, *, resume=False):
    """先整批核验，再逐个取回登记过的旧文件。不递归删除目录或新增文件。"""
    with contextlib.ExitStack() as stack:
        checked = []
        for i, (item, files) in enumerate(versions):
            require(fingerprint(files) == item["digest"], "登记清单摘要已改变", "STALE_REVISION")
            if os.name=="nt" and item.get("windows_stamps"):
                files=[dict(f,stamp=item["windows_stamps"][f["path"]]) for f in files]
            try:
                root = stack.enter_context(directory(store.root, *relative(pid, item["id"]).parts))
                stamps = check_manifest(root, files, resume=resume and i > 0)
            except (Problem, ValueError, FileNotFoundError, NotADirectoryError) as exc:
                raise Problem(
                    "STALE_REVISION",
                    "登记文件缺失、被替换或内容变化，本次未删除文件",
                    protected=item["id"],
                ) from exc
            checked.append((root, stamps, files))
        before_delete()
        current, marked, _ = checked[0]
        for path, stamp in marked.items():
            *sub, name = path.split("/")
            with directory(current, "output", *sub) as parent:
                _same(parent, name, stamp)
        removed = 0
        for root, stamps, files in checked[1:]:
            for file in files:
                path = file["path"]
                stamp = stamps[path]
                if stamp is None:
                    removed += file["bytes"]
                    continue
                *sub, name = path.split("/")
                with directory(root, "output", *sub) as parent:
                    claim = _claim(file)
                    if not _exists(root, claim):
                        _same(parent, name, stamp)
                        if os.name=="nt":
                            os.rename(parent/name,root/claim)
                        else:
                            os.rename(name, claim, src_dir_fd=parent, dst_dir_fd=root)
                    else:
                        require(resume, "清理暂存位置已占用，已保留原文件", "CONFLICT")
                    # 移入本版本私有区后再核对 inode。若遇到替换则保留现场，不删除替换物。
                    taken = _stat(root,claim)
                    require(
                        stat.S_ISREG(taken.st_mode) and identity(taken)[:4] == stamp[:4],
                        "清理时文件被替换，已保留现场供核对",
                        "STALE_REVISION",
                    )
                    if os.name=="nt":
                        (root/claim).unlink()
                    else:
                        os.unlink(claim, dir_fd=root)
                    removed += stamp[2]
        return removed
