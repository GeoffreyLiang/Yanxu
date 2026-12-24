"""按当前 T3 身份复制源码快照，或为数据和权重登记 Windows 只读引用。"""

import base64
import codecs
import contextlib
import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile

from .gitstore import ident
from .ideas import field
from .rules import Problem, fingerprint, require
from .safety import danger_names, relative_file, secret_rx, skip_parts
from .storage import SPACE_RESERVE, uid

MAX_FILES = 4096
MAX_BYTES = 512 << 20
MAX_READ = 256 << 10
CHUNK = 4 << 20
WEIGHTS = {".pt", ".pth", ".ckpt", ".safetensors", ".onnx", ".gguf", ".weights"}
REFERENCES = {"dataset", "weights"}
PAGE = 100
SKIP = {s.casefold() for s in skip_parts | danger_names} | {
    "appdata",
    "programdata",
    "windows",
    "system volume information",
    "$recycle.bin",
    "codexhome",
    "personalknowledge",
    "local.json",
    "cookies",
    "login data",
    "ntuser.dat",
    "private",
    "secrets",
    "credentials",
    "auth.json",
    "authorized_keys",
    "known_hosts",
    "provider-presets.json",
    "keyring",
    "config.private",
    "login data-journal",
    "wallet.dat",
}
PRIVATE = (
    ".pem",
    ".pfx",
    ".key",
    ".p12",
    ".crt",
    ".jks",
    ".kdbx",
    ".db",
    ".sqlite",
    ".vhdx",
    ".vhd",
    ".exe",
    ".dll",
    ".lnk",
    ".url",
    ".local.json",
    ".ovpn",
)
FLAGS = 0 if os.name=="nt" else os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
STALE = "源文件或清单已变化，请重新预览并申请"


def private(name):
    n = name.casefold()
    return (
        n.startswith(
            (
                ".",
                "id_rsa",
                "id_ed25519",
                "credential.",
                "credentials.",
                "secret.",
                "secrets.",
                "password.",
                "passwords.",
            )
        )
        or n in SKIP
        or n.endswith(PRIVATE)
        or secret_rx.search(name)
    )


def normalized(value):
    require(isinstance(value, str) and value and len(value) <= 1024, "请填写 Windows 绝对路径")
    raw = value.replace("\\", "/")
    match = re.fullmatch(r"(?:([a-zA-Z]):|/mnt/([a-z]))/(.+?)/?", raw)
    require(match, "请指定 Windows 盘符下的文件或目录，不支持整盘或网络路径", "SCOPE_DENIED")
    drive = (match[1] or match[2]).lower()
    parts = match[3].split("/")
    require(
        len(parts) <= 64
        and all(
            part
            and not private(part)
            and not part.endswith((" ", "."))
            and not re.search(r'[:*?"<>|\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]', part)
            for part in parts
        ),
        "路径包含私有目录、敏感文件或无效片段",
        "SCOPE_DENIED",
    )
    require(
        not (parts[0].lower() == "users" and len(parts) < 3), "请选择具体资料目录", "SCOPE_DENIED"
    )
    if os.name == "nt":
        from .win_files import local, piece
        return local(Path(drive.upper()+":/", *map(piece,parts)))
    return Path("/mnt", drive, *parts)


@contextlib.contextmanager
def opened(parent, name, device=None, directory=False):
    if os.name == "nt":
        from .win_files import opened as win_opened
        with win_opened(parent,name,device,directory) as value:
            yield value
        return
    fd = os.open(name, FLAGS | (os.O_DIRECTORY if directory else 0), dir_fd=parent)
    try:
        st = os.fstat(fd)
        require(device is None or device == st.st_dev, "拒绝跨挂载点", "SCOPE_DENIED")
        require(
            stat.S_ISDIR(st.st_mode) or (stat.S_ISREG(st.st_mode) and st.st_nlink == 1),
            "只支持独立普通文件和目录",
            "SCOPE_DENIED",
        )
        yield fd, st
    finally:
        os.close(fd)


@contextlib.contextmanager
def source_fd(source):
    if os.name=="nt":
        with contextlib.ExitStack() as stack:
            parent=Path(source.anchor)
            volume=parent.stat()
            for name in source.parts[1:]:
                parent,info=stack.enter_context(opened(parent,name,volume.st_dev))
            yield parent,info
        return
    mount = Path("/mnt", source.parts[2])
    require(mount.is_mount(), "对应 Windows 盘符未挂载", "NOT_FOUND")
    with contextlib.ExitStack() as stack:
        parent, volume = stack.enter_context(opened(None, mount, directory=True))
        for name in source.parts[3:]:
            parent, info = stack.enter_context(opened(parent, name, volume.st_dev))
        yield parent, info


def stream(fd, info, *, dest=None, offset=0, length=0, scan=False):
    """一次顺序读取完成校验及可选复制。只保留所需分片。"""
    sha = hashlib.sha256()
    count = 0
    window = b""
    prior = b""
    while block := os.read(fd, 1 << 17):
        require(count + len(block) <= info.st_size, STALE, "STALE_REVISION")
        if scan:
            part = prior + block
            if secret_rx.search(part.decode("utf8", errors="replace")):
                return None, None
            prior = block[-4096:]
        if dest is not None:
            dest.write(block)
        if length and count + len(block) > offset and count < offset + length:
            window += block[max(0, offset - count) : offset + length - count]
        count += len(block)
        sha.update(block)
    end = os.fstat(fd)
    require(
        count == info.st_size
        and end.st_nlink == 1
        and end.st_mtime_ns == info.st_mtime_ns
        and end.st_ctime_ns == info.st_ctime_ns,
        STALE,
        "STALE_REVISION",
    )
    return sha.hexdigest(), window


def scan(source, *, destination=None, expected=None, mode="snapshot"):
    listing = []
    total = 0
    seen = 0
    want = {f["path"]: f for f in (expected or [])}

    def visit(fd, st, rel):
        nonlocal total, seen
        if stat.S_ISDIR(st.st_mode):
            require(len(Path(rel).parts) < 48, "目录层级过深")
            names = []
            with os.scandir(fd) as entries:
                for ent in entries:
                    seen += 1
                    require(seen <= MAX_FILES * 2, "请缩小目录范围", "DISK_BUDGET")
                    names.append(ent.name)
            for name in sorted(names):
                child = rel + "/" + name if rel else name
                if private(name):
                    listing.append(
                        dict(
                            path="[隐藏敏感名称]" if secret_rx.search(child) else child,
                            excluded="私有配置、凭据或非资料目录",
                        )
                    )
                    continue
                relative_file(child)
                require(not re.search(r"[\u202a-\u202e\u2066-\u2069]", child), "文件名含控制字符")
                with opened(fd, name, st.st_dev) as (sub, meta):
                    visit(sub, meta, child)
            return
        relative_file(rel)
        require(len(listing) < MAX_FILES, "最多 4096 项，请拆分", "DISK_BUDGET")
        total += st.st_size
        if mode != "snapshot":
            listing.append(dict(path=rel, bytes=st.st_size, excluded="", version=version(st)))
            return
        require(
            total <= MAX_BYTES,
            "快照最多 512 MiB。数据集用 dataset、权重用 weights 只读引用",
            "DISK_BUDGET",
        )
        if destination is None:
            sha, _ = stream(fd, st, scan=True)
        else:
            item = want.get(rel)
            require(item and item.get("bytes") == st.st_size, STALE, "STALE_REVISION")
            if item["excluded"]:
                sha, _ = stream(fd, st, scan=True)
            else:
                file = destination / rel
                file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with file.open("xb") as out:
                    sha, _ = stream(fd, st, dest=out)
                file.chmod(0o400)
                require(sha == item["sha256"], STALE, "STALE_REVISION")
        row = dict(path=rel, bytes=st.st_size, excluded="" if sha else "疑似凭据")
        if sha:
            row["sha256"] = sha
        listing.append(row)

    try:
        with source_fd(source) as (fd, st):
            is_dir = stat.S_ISDIR(st.st_mode)
            visit(fd, st, "" if is_dir else source.name)
    except (OSError, ValueError) as exc:
        raise Problem(
            "SCOPE_DENIED", "路径不可访问、名称无效或含链接，请核对 Windows 路径"
        ) from exc
    require(len(listing) <= MAX_FILES, "最多 4096 项，请拆分", "DISK_BUDGET")
    included = [f for f in listing if not f["excluded"]]
    require(included, "没有可导入的文件，请检查排除项", "UNSAFE_FILE")
    if mode == "auto":
        if all(Path(x["path"]).suffix.lower() in WEIGHTS for x in included):
            mode = "weights"
        elif total > MAX_BYTES:
            mode = "dataset"
        else:
            return scan(source)
    return dict(
        **({"mode": mode} if mode in REFERENCES else {}),
        name=source.name,
        source_kind="directory" if is_dir else "file",
        files=listing,
        included=len(included),
        excluded=len(listing) - len(included),
        bytes=sum(x["bytes"] for x in included),
    )


def version(st):
    return [st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


@contextlib.contextmanager
def reference_fd(row, meta):
    """逐级打开清单项，拒绝链接、路径替换和跨盘访问。"""
    root = normalized(row["local_source"])
    name = relative_file(meta["path"])
    if row["manifest"]["source_kind"] == "file":
        require(name == root.name, STALE, "STALE_REVISION")
    else:
        root = normalized(str(root / name))
    with source_fd(root) as (fd, st):
        stamp=row.get("windows_stamps",{}).get(meta["path"],meta["version"]) if os.name=="nt" else meta["version"]
        require(
            stat.S_ISREG(st.st_mode) and version(st) == stamp, STALE, "STALE_REVISION"
        )
        yield fd
        require(version(os.fstat(fd)) == stamp, STALE, "STALE_REVISION")


def block_at(fd, meta, start):
    length = min(CHUNK, meta["bytes"] - start)
    data = bytearray()
    while len(data) < length:
        if os.name=="nt":
            os.lseek(fd,start+len(data),os.SEEK_SET)
            part=os.read(fd,length-len(data))
        else:
            part = os.pread(fd, length - len(data), start + len(data))
        require(part, STALE, "STALE_REVISION")
        data.extend(part)
    return bytes(data)


def verify_source(row):
    manifest = row["manifest"]
    require(
        scan(normalized(row["local_source"]), mode=manifest["mode"]) == manifest,
        STALE,
        "STALE_REVISION",
    )
    files = []
    for meta in manifest["files"]:
        item = dict(meta)
        files.append(item)
        if meta["excluded"]:
            continue
        with reference_fd(row, meta) as fd:
            sha, chunks, prior = hashlib.sha256(), [], b""
            for start in range(0, meta["bytes"], CHUNK):
                raw = block_at(fd, meta, start)
                part = prior + raw
                # 用固定前缀预筛选，避免在大型二进制文件上反复执行全文正则。
                lower = part.lower()
                if any(
                    s in lower
                    for s in (
                        b"-----begin",
                        b"bearer",
                        b"ghp_",
                        b"github_pat_",
                        b"sk-",
                        b"akia",
                        b"password",
                        b"secret",
                        b"access",
                        b"api",
                        b"authorization",
                        b"http",
                    )
                ):
                    if secret_rx.search(part.decode("utf8", errors="replace")):
                        item["excluded"] = "疑似凭据"
                        break
                prior = raw[-4096:]
                sha.update(raw)
                chunks.append(hashlib.sha256(raw).hexdigest())
            else:
                item.update(sha256=sha.hexdigest(), chunks=chunks)
    included = [m for m in files if not m["excluded"]]
    require(included, "没有可引用的文件，请核对敏感项", "UNSAFE_FILE")
    return dict(
        manifest,
        files=files,
        included=len(included),
        excluded=len(files) - len(included),
        bytes=sum(m["bytes"] for m in included),
    )


def reference_slice(fd, meta, offset, length):
    stop = min(offset + length, meta["bytes"])
    buf = bytearray()
    for start in range(offset // CHUNK * CHUNK, stop, CHUNK):
        raw = block_at(fd, meta, start)
        require(
            hashlib.sha256(raw).hexdigest() == meta["chunks"][start // CHUNK],
            STALE,
            "STALE_REVISION",
        )
        buf.extend(raw[max(0, offset - start) : stop - start])
    return bytes(buf)


def check_reference(c, row, idea, mode):
    require(
        mode in REFERENCES and row["idea"] == idea and row["manifest"].get("mode") == mode,
        "只允许本 Idea 中用途一致的引用",
        "SCOPE_DENIED",
    )
    require(
        public(c, row)["status"] == "ready"
        and row.get("local_source")
        and fingerprint([c.pid, idea, row["binding"], row["local_source"], row["manifest"]])
        == row["signature"]
        and fingerprint(row["verified"]) == row["version"],
        "引用不可用，请重新登记",
        "STALE_REVISION",
    )
    return dict(
        id=row["id"],
        version=row["version"],
        label=row["label"],
        bytes=row["bytes"],
        files=row["included"],
        kind=row["manifest"]["source_kind"],
    )


def input_refs(c, idea, data):
    refs = {}
    for mode in ("dataset", "weights"):
        value = data.get(mode)
        if isinstance(value, str) and value.startswith("ref:"):
            row = c.get(value[4:], "local_import")
            refs[mode] = check_reference(c, row, idea, mode)
    return refs


def check_binding(c, binding, idea):
    b = c.get(binding, "binding")
    require(
        b["active"]
        and b["mode"] == "t3"
        and b.get("idea") == idea
        and b["role"] == ("agent" if idea else "manager"),
        "会话已失效",
        "SCOPE_DENIED",
    )
    p = c.project()
    require(
        not p["fixture"] and not p["stopped"], "样例项目或已停止项目禁用本地导入", "SCOPE_DENIED"
    )
    return b


def signature(c, source, data):
    return fingerprint([c.pid, c.auth["idea"], c.auth["binding"], str(source), data])


def page(rows, offset):
    require(type(offset) is int and 0 <= offset <= len(rows), "无效的清单位置")
    return dict(
        files=[
            {k: v for k, v in row.items() if k != "chunks"} for row in rows[offset : offset + PAGE]
        ],
        total=len(rows),
        next_offset=offset + PAGE if offset + PAGE < len(rows) else None,
    )


def decision_for(c, row):
    if row.get("decision"):
        return c.get(row["decision"], "decision")
    require(row.get("automatic") is True, "缺少导入依据", "SCOPE_DENIED")
    return None


def public(c, row):
    decision = decision_for(c, row)
    status = row["status"]
    if decision and decision["status"] != "approved":
        status = decision["status"]
    out = dict(
        import_id=row["id"],
        mode=row["manifest"].get("mode", "snapshot"),
        decision=row.get("decision"),
        status=status,
        label=row["label"],
        bytes=row["bytes"],
        included=row["included"],
        reason=row.get("reason", ""),
    )
    if status == "ready":
        out["path"] = row["path"]
        if out["mode"] in REFERENCES:
            out["version"] = row["version"]
            out["input"] = "ref:" + row["id"]
    elif status == "queued":
        out["message"] = (
            "正在后台校验 Windows 原件，完成后只读引用，不复制。"
            if out["mode"] in REFERENCES
            else "正在后台复制，无需确认。"
        ) + "用 yanxu_local_read(import_id) 查询，ready 后可读。"
    elif status == "pending":
        out["message"] = (
            "磁盘预算不足，已暂停。请释放空间后在 T3 批准重试。"
            if decision["details"].get("budget")
            else "旧版申请仍在等待 T3 审批。"
        )
    return out


def summary(c, idea):
    return [public(c, r) for r in c.items("local_import", idea=idea)[-20:]]


def copy_size(data):
    if data.get("mode") in REFERENCES:
        # 只预留清单和分块摘要的空间，不按原始文件大小占用 WSL 预算。
        return (len(data["files"]) + 16) * 4096 + ((data["bytes"] // CHUNK) + 1) * 256
    return data["bytes"] + (len(data["files"]) + 16) * 4096


def budget_review(hub, c, row, space):
    if getattr(c.store,"autonomous",False):
        from .autonomy import notice
        reason="磁盘空间不足，等待可用空间恢复"
        notice(c,row["idea"],"disk.wait",reason,remaining=space["remaining"])
        return c.update(row,status="space_wait",reason=reason)
    data = row["manifest"]
    source = Path(row["local_source"])
    details = dict(
        mode=data.get("mode", "snapshot"),
        source=" › ".join([source.drive[0]+" 盘",*source.parts[1:]] if os.name=="nt" else [source.parts[2].upper() + " 盘", *source.parts[3:]]),
        label=row["label"],
        signature=row["signature"],
        binding=row["binding"],
        included=data["included"],
        excluded=data["excluded"],
        bytes=data["bytes"],
        sample=[f["path"] for f in data["files"] if not f["excluded"]][:8],
        budget=dict(
            needed=copy_size(data) + SPACE_RESERVE,
            remaining=space["remaining"],
            limit=space["limit"],
        ),
    )
    d = hub._decision(
        c, "local_import", row["id"], "磁盘预算不足 · " + row["label"], details, row["idea"]
    )
    return c.update(row, status="waiting", automatic=False, decision=d["id"])


def execute(hub, auth, op, args):
    allowed = {
        "local_read": {"import_id", "path", "offset", "length", "encoding"},
        "local_preview": {"path", "offset", "mode"},
        "local_import": {"path", "signature", "label", "mode"},
    }
    require(
        isinstance(args, dict) and set(args) <= allowed[op],
        "不可指定身份、目标目录或审批状态",
        "SCOPE_DENIED",
    )
    require(not hub.t3.provider, "演练禁止访问本机原始文件", "SCOPE_DENIED")
    pid, idea = auth["project"], auth["idea"]

    def context(db):
        c = hub.sysctx(db, pid)
        b = check_binding(c, auth["binding"], idea)
        require(b["session_key"] == auth["session_key"], "绑定已更换", "SCOPE_DENIED")
        c.auth = auth
        c.actor = auth["actor"]
        return c

    with hub.store.tx() as db:
        c = context(db)
        if op == "local_read":
            result = read_snapshot(c, args)
    if op == "local_read":
        with hub.store.tx() as db:
            context(db)
        return result
    source = normalized(args.get("path"))
    mode = args.get("mode", "auto")
    require(mode in ("auto", "snapshot", "dataset", "weights"), "无效的导入方式")
    data = scan(source, mode=mode)
    stamp = signature(c, source, data)
    if op == "local_preview":
        with hub.store.tx() as db:
            context(db)
        return {
            **data,
            "mode": data.get("mode", "snapshot"),
            **page(data["files"], args.get("offset", 0)),
            "signature": stamp,
        }
    require(stamp == args.get("signature"), STALE, "STALE_REVISION")
    label = field(args, "label", 120, True).strip() or source.name[:120]
    with hub.store.tx(True) as db:
        c = context(db)
        for r in c.items("local_import", idea=idea, signature=stamp):
            current = public(c, r)
            if current["status"] in ("pending", "queued", "ready","space_wait"):
                return current
        space = hub.store.space()
        from .autonomy import disk_plan
        disk_plan(c,idea,copy_size(data))
        r = c.create(
            "local_import",
            dict(
                idea=idea,
                label=label,
                decision=None,
                automatic=True,
                status="queued",
                binding=auth["binding"],
                signature=stamp,
                local_source=str(source),
                manifest=data,
                bytes=data["bytes"],
                included=data["included"],
            ),
            uid("import"),
        )
        if space["remaining"] < copy_size(data) + SPACE_RESERVE:
            r = budget_review(hub, c, r, space)
        else:
            c.event(
                "local.import_queued",
                r["id"],
                idea=idea,
                binding=auth["binding"],
                files=data["included"],
                bytes=data["bytes"],
            )
        return public(c, r)


def approve(c, d):
    row = c.get(d["subject"], "local_import")
    require(
        row["status"] == "waiting"
        and row["decision"] == d["id"]
        and row["signature"] == d["details"]["signature"]
        and row["idea"] == d["idea"],
        "导入请求已改变",
        "STALE_REVISION",
    )
    check_binding(c, row["binding"], row["idea"])
    c.update(row, status="queued")


def tick(hub):
    if getattr(hub.store,"autonomous",False):
        with hub.store.tx(True) as db:
            waiting=db.execute("SELECT project,id FROM objects WHERE kind='local_import' AND json_extract(data,'$.status')='space_wait'").fetchall()
            if waiting:
                available=hub.store.space()["remaining"]
                for pid,key in waiting:
                    c=hub.sysctx(db,pid)
                    row=c.get(key,"local_import")
                    if available>=copy_size(row["manifest"])+SPACE_RESERVE:
                        c.update(row,status="queued",reason="")
                        break
    with hub.store.tx() as db:
        pending = db.execute(
            "SELECT project,id FROM objects WHERE kind='local_import' "
            "AND json_extract(data,'$.status')='queued' ORDER BY rowid LIMIT 1"
        ).fetchone()
        if not pending:
            return
        pid, key = pending
        c = hub.sysctx(db, pid)
        r = c.get(key, "local_import")

    def verify(c):
        decision = decision_for(c, r)
        check_binding(c, r["binding"], r["idea"])
        if decision:
            require(
                decision["status"] == "approved"
                and decision["type"] == "local_import"
                and decision["signature"] == fingerprint(decision["details"])
                and decision["subject"] == key
                and decision["details"]["signature"] == r["signature"],
                "审批范围已失效",
                "STALE_REVISION",
            )
        require(
            c.get(key, "local_import", r["revision"])["status"] == "queued"
            and fingerprint([pid, r["idea"], r["binding"], r["local_source"], r["manifest"]])
            == r["signature"],
            "导入范围已失效",
            "STALE_REVISION",
        )

    try:
        with hub.store.tx() as db:
            verify(hub.sysctx(db, pid))
        hub.store.space(copy_size(r["manifest"]))
        if r["manifest"].get("mode") in REFERENCES:
            verified = verify_source(r)
            with hub.store.tx(True) as db:
                c = hub.sysctx(db, pid)
                verify(c)
                c.update(
                    r,
                    status="ready",
                    path="ref:" + key,
                    verified=verified,
                    version=fingerprint(verified),
                    included=verified["included"],
                    bytes=verified["bytes"],
                )
                c.event("local.referenced", key, idea=r["idea"], files=verified["included"])
            return
        base = hub.store.root / "imports"
        require(not base.is_symlink() and base.resolve() == base, "导入目录异常", "SCOPE_DENIED")
        target = base / ident(key)
        require(
            not target.exists() and not target.is_symlink(), "目录已存在，请重新核对", "CONFLICT"
        )
        with tempfile.TemporaryDirectory(prefix=".copy-", dir=base) as tmp:
            stage = Path(tmp)
            data = scan(
                normalized(r["local_source"]), destination=stage, expected=r["manifest"]["files"]
            )
            require(data == r["manifest"], STALE, "STALE_REVISION")
            hub.store.space(65536)
            with hub.store.tx(True) as db:
                c = hub.sysctx(db, pid)
                verify(c)
                c.update(r, status="ready", path="imports/" + key, local_source=None)
                c.event("local.imported", key, idea=r["idea"], files=r["included"])
                stage.rename(target)
    except (OSError, ValueError, Problem) as exc:
        why = exc.message if isinstance(exc, Problem) else "读取失败，请检查 Windows 原件与剩余空间"
        with hub.store.tx(True) as db:
            c = hub.sysctx(db, pid)
            row = c.get(key, "local_import")
            if row["status"] == "queued":
                if isinstance(exc, Problem) and exc.code == "DISK_BUDGET" and row.get("automatic"):
                    budget_review(hub, c, row, hub.store.space())
                    return
                c.update(row, status="failed", reason=why, local_source=None)
                c.event("local.import_failed", key, idea=r["idea"], reason=why)


def worker(hub, stop):
    while not stop.wait(1):
        try:
            tick(hub)
        except Exception as exc:
            hub.local_import_error = type(exc).__name__
            stop.wait(4)


def read_snapshot(c, args):
    row = c.get(args.get("import_id"), "local_import")
    require(
        row.get("idea") == c.auth["idea"],
        "资料不属于此会话范围",
        "SCOPE_DENIED",
    )
    out = public(c, row)
    if out["status"] != "ready":
        return out
    manifest = row.get("verified", row["manifest"])
    rows = [r for r in manifest["files"] if not r["excluded"]]
    offset = args.get("offset", 0)
    if "path" not in args:
        return {**out, **page(rows, offset)}
    try:
        name = relative_file(args["path"])
    except ValueError as exc:
        raise Problem("SCOPE_DENIED", "仅限清单中的相对路径") from exc
    meta = next((f for f in rows if f["path"] == name), None)
    require(meta, "文件未在可读清单中", "SCOPE_DENIED")
    length = args.get("length", MAX_READ)
    mode = args.get("encoding", "utf8")
    require(
        type(offset) is int
        and 0 <= offset <= meta["bytes"]
        and type(length) is int
        and 0 < length <= MAX_READ
        and mode in ("utf8", "base64"),
        "偏移或分片长度无效",
    )
    try:
        if out["mode"] in REFERENCES:
            check_reference(c, row, row["idea"], out["mode"])
            with reference_fd(row, meta) as fd:
                buf = reference_slice(fd, meta, offset, length)
                sha = meta["sha256"]
        else:
            with contextlib.ExitStack() as stack:
                fd, st = stack.enter_context(opened(None, c.store.root, directory=True))
                for part in ("imports", row["id"], *name.split("/")):
                    fd, st = stack.enter_context(opened(fd, part, st.st_dev))
                require(
                    stat.S_ISREG(st.st_mode) and st.st_size == meta["bytes"],
                    "快照已变化",
                    "STALE_REVISION",
                )
                sha, buf = stream(fd, st, offset=offset, length=length)
                require(sha == meta["sha256"], "快照校验未通过", "STALE_REVISION")
    except OSError as exc:
        raise Problem("SCOPE_DENIED", "原件或快照缺失、链接或不可访问") from exc
    end = offset + len(buf)
    if mode == "base64":
        text = base64.b64encode(buf).decode("ascii")
    else:
        try:
            decoder = codecs.getincrementaldecoder("utf8")()
            text = decoder.decode(buf, final=end == meta["bytes"])
            end -= len(decoder.getstate()[0])
            require(end > offset or offset == meta["bytes"], "请增大分片长度")
            require("\0" not in text, "二进制请用 base64 分片读取", "UNSAFE_FILE")
        except UnicodeDecodeError as exc:
            raise Problem("UNSAFE_FILE", "请用上一页偏移，二进制请用 base64 分片读取") from exc
    return {
        **out,
        "file": name,
        "content": text,
        "encoding": mode,
        "sha256": sha,
        "file_bytes": meta["bytes"],
        "offset": offset,
        "next_offset": end if end < meta["bytes"] else None,
    }
