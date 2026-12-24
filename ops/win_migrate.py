"""Offline switch utility. Only this import command requires the old Ubuntu installation."""

import argparse
import contextlib
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tarfile
from pathlib import Path
from collections import Counter

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from server.rules import require, Problem  # noqa: E402
from server.safety import digest_file  # noqa: E402
from server.win_files import piece  # noqa: E402
from server.win_sandbox import private_root  # noqa: E402

WSL_CODE = r"""
import hashlib,os,sys,json,sqlite3,tarfile
from pathlib import Path
root=Path(sys.argv[2]).expanduser().resolve()
assert root.is_relative_to(Path.home()) and root!=Path.home()
assert os.getuid() and (root/"state/.research-hub").is_file()
action=sys.argv[1]
db=sqlite3.connect('file:'+str(root/'state/hub.db')+'?mode=ro',uri=True)
if action=='history':
 t3=sqlite3.connect((root/'state/t3-workbench/.t3/userdata/statev2.sqlite').as_uri()+'?mode=ro',uri=True)
 ids={r[0] for r in db.execute("select json_extract(data,'$.thread') from objects where kind='binding' and json_extract(data,'$.active')=1")}
 threads={tid:[] for tid in ids}
 for tid,role,stamp,payload in t3.execute("select thread_id,role,created_at,payload_json from orchestration_v2_projection_messages where streaming=0 order by created_at,rowid"):
  if tid in threads and role in ("user","assistant"):
   m=json.loads(payload)
   threads[tid].append(dict(role=role,at=stamp,text=m.get("text") or "",attachments=len(m.get("attachments") or [])))
 print(json.dumps(threads))
elif action=='snapshot':
 copy=sqlite3.connect(':memory:')
 db.backup(copy)
 sys.stdout.buffer.write(copy.serialize())
elif action=='stream':
 with tarfile.open(mode='w|',fileobj=sys.stdout.buffer,bufsize=1<<20) as tar:
  tar.dereference=True
  for name in json.load(sys.stdin):
   item=root/name
   assert not item.is_symlink() and item.resolve()==item and item.is_file()
   tar.add(item,arcname=name,recursive=False)
else:
 result={}
 for sub in ("projects","reports","imports","backups","traces","state/android.json","state/.research-hub","state/t3-workbench/workspace"):
  p=root/sub
  if not p.exists(): continue
  for src in ([p] if p.is_file() else p.rglob('*')):
   assert not src.is_symlink()
   name=src.relative_to(root).as_posix()
   if src.is_dir():result[name]=None
   elif src.is_file():
    s=src.stat()
    result[name]=[s.st_size,s.st_mtime_ns]
    if action=="hash":
     with src.open('rb') as f: result[name].append(hashlib.file_digest(f,'sha256').hexdigest())
   else:raise ValueError('special file')
 print(json.dumps(result))
"""


def wsl(args, action):
    return [
        "wsl.exe",
        "-d",
        args.distro,
        "-u",
        args.user,
        "--exec",
        "python3",
        "-EsB",
        "-c",
        WSL_CODE,
        action,
        args.source,
    ]


def report(root, name, data):
    f = root / name
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8")
    tmp.replace(f)


def inventory(args, action="hash"):
    raw = subprocess.check_output(wsl(args, action), stderr=subprocess.DEVNULL)
    files = json.loads(raw)
    require(len(files) == len({k.casefold() for k in files}), "大小写冲突")
    for k in files:
        for part in k.split("/"):
            piece(part)
    return files


def stage(args):
    root = args.target
    if not root.exists():
        root.mkdir(parents=True)
        private_root(root)
        (root / ".staging").write_text("native-v1")
    require(
        (root / ".staging").read_text() == "native-v1" and not root.is_junction(),
        "只可导入到新的专用目录",
    )
    src = inventory(args)
    todo = {}
    for name, meta in src.items():
        f = root / name
        require(f.resolve() == f, "目标有外链")
        if meta is None:
            f.mkdir(parents=True, exist_ok=True)
        elif not f.exists() or f.stat().st_size != meta[0] or digest_file(f) != meta[2]:
            todo[name] = meta
    print(
        "copy",
        len(todo),
        "files",
        sum(x[0] for x in todo.values()),
        "bytes",
        flush=True,
    )
    if todo:
        with subprocess.Popen(
            wsl(args, "stream"),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as proc:
            proc.stdin.write(json.dumps(list(todo)).encode())
            proc.stdin.close()
            with tarfile.open(fileobj=proc.stdout, mode="r|", bufsize=1 << 20) as tar:
                for member in tar:
                    meta = todo.pop(member.name)
                    require(
                        member.isfile() and member.size == meta[0], "源文件在复制中变化"
                    )
                    out = root / member.name
                    out.parent.mkdir(exist_ok=True, parents=True)
                    tmp = out.with_name(".yx-copy-" + os.urandom(8).hex())
                    digest = hashlib.sha256()
                    with tar.extractfile(member) as stream, tmp.open("xb") as f:
                        while block := stream.read(1 << 20):
                            digest.update(block)
                            f.write(block)
                    require(
                        digest.hexdigest() == meta[2] and digest_file(tmp) == meta[2],
                        "复制校验失败",
                    )
                    tmp.replace(out)
            proc.stdout.read()
            require(proc.wait() == 0 and not todo, "源复制未完成")
    before = root / "state/hub.db"
    require(not before.with_name("hub.db-wal").exists(), "目标库还在运行")
    tmp = before.with_suffix(".importing")
    tmp.write_bytes(
        subprocess.check_output(wsl(args, "snapshot"), stderr=subprocess.DEVNULL)
    )
    with contextlib.closing(sqlite3.connect(tmp)) as db:
        require(
            db.execute("pragma integrity_check").fetchone() == ("ok",)
            and not db.execute("pragma foreign_key_check").fetchall(),
            "数据库校验异常",
        )
        counts = dict(
            db.execute("select kind,count(*) from objects group by 1").fetchall()
        )
    tmp.replace(before)
    report(root, "migration-source.json", src)
    report(
        root,
        "migration-receipt.json",
        dict(
            files=sum(1 for v in src.values() if v),
            bytes=sum(v[0] for v in src.values() if v),
            counts=counts,
            sha256=digest_file(before),
        ),
    )
    print("snapshot", counts, flush=True)


def references(root):
    """Verify original inputs against recorded content, preserve existing IDs and versions."""
    from server.local_imports import normalized, source_fd, version
    from server.rules import fingerprint

    require((root / ".staging").exists(), "仅迁移时执行")
    done = {}
    checked = {}
    issues = []
    with contextlib.closing(
        sqlite3.connect((root / "state/hub.db").as_uri() + "?mode=ro", uri=True)
    ) as db:
        for key, raw in db.execute(
            "select id,data from objects where kind='local_import' and json_extract(data,'$.status')='ready'"
        ):
            row = json.loads(raw)
            if not row.get("local_source"):
                continue
            require(fingerprint(row["verified"]) == row["version"], "清单摘要不符")
            folder = normalized(row["local_source"])
            stamps = {}
            for meta in row["verified"]["files"]:
                if meta["excluded"]:
                    continue
                path = (
                    folder
                    if row["manifest"]["source_kind"] == "file"
                    else folder / meta["path"]
                )
                try:
                    with source_fd(path) as (fd, st):
                        current = version(st)
                        idx = (str(path).lower(), *current)
                        if idx not in checked:
                            with os.fdopen(os.dup(fd), "rb") as f:
                                checked[idx] = hashlib.file_digest(
                                    f, "sha256"
                                ).hexdigest()
                        require(
                            checked[idx] == meta["sha256"]
                            and st.st_size == meta["bytes"],
                            "内容变化",
                        )
                        stamps[meta["path"]] = current
                except (ValueError, OSError, Problem) as e:
                    issues.append((key, type(e).__name__))
            done[key] = dict(version=row["version"], files=stamps)
        report(
            root,
            "migration-inputs.json",
            dict(
                references=done,
                issues=issues,
                files=len(checked),
                bytes=sum(idx[2] for idx in checked),
            ),
        )
    print(
        "verified files",
        len(checked),
        "references",
        len(done),
        "issues",
        len(issues),
        Counter(m for _, m in issues),
    )


def prepare(root):
    from server.gitstore import Repo, git, ident
    from server.reconstruction_files import check_manifest, directory
    from server.rules import fingerprint, serial
    from server.storage import now
    from server.win_host import check_idle

    require((root / ".staging").exists(), "仅准备迁移副本")
    refs = json.loads((root / "migration-inputs.json").read_text(encoding="utf8"))
    require(not refs["issues"], "有输入与历史记录不匹配")
    receipt = json.loads((root / "migration-receipt.json").read_text(encoding="utf8"))
    require(digest_file(root / "state/hub.db") == receipt["sha256"], "原始导入库已变化")
    counts = Counter()
    with contextlib.closing(sqlite3.connect(root / "state/hub.db")) as db, db:
        require(check_idle(db), "源库还有活动作业")
        db.execute("begin immediate")
        for pid, data in db.execute("select id,data from projects"):
            repo = Repo(root / "projects" / ident(pid))
            for wt in (repo.repo / "worktrees").glob("*"):
                name = ident(wt.name)
                tree = repo.trees / name
                require(tree.exists() and wt.is_dir(), "工作树元数据不完整")
                (tree / ".git").write_text(
                    "gitdir: " + wt.as_posix() + "\n", encoding="utf8", newline="\n"
                )
                (wt / "gitdir").write_text(
                    (tree / ".git").as_posix() + "\n", encoding="utf8", newline="\n"
                )
                repo.inspect(name)
                counts["worktrees"] += 1
            git(repo.repo, "fsck", "--full", "--no-reflogs")
            repo.verify_original(json.loads(data).get("manifest"))
            for key, body in db.execute(
                "select id,data from objects where kind='variant' and project=?", (pid,)
            ):
                v = json.loads(body)
                repo.inspect(key, v["commit"])
                counts["variants"] += 1
            for key, body in db.execute(
                "select id,data from objects where project=? and kind='reconstruction' and json_extract(data,'$.status') in ('ready','current','blocked')",
                (pid,),
            ):
                r = json.loads(body)
                manifest = json.loads(
                    db.execute(
                        "select data from objects where project=? and id=? and kind='reconstruction_manifest'",
                        (pid, r["manifest"]),
                    ).fetchone()[0]
                )
                require(fingerprint(manifest["files"]) == r["digest"], "重建清单不一致")
                files = [
                    {k: v for k, v in f.items() if k != "stamp"}
                    for f in manifest["files"]
                ]
                with directory(root, "projects", pid, "reconstructions", key) as handle:
                    check_manifest(handle, files, incoming=True)
                r["windows_stamps"] = {f["path"]: f["stamp"] for f in files}
                db.execute("update objects set data=? where id=?", (serial(r), key))
                counts["reconstructions"] += 1
            for key, body in db.execute(
                "select id,data from objects where project=? and kind='local_import' and json_extract(data,'$.status')='ready'",
                (pid,),
            ):
                r = json.loads(body)
                if r.get("local_source"):
                    item = refs["references"][key]
                    require(item["version"] == r["version"], "引用版本变化")
                    r["windows_stamps"] = item["files"]
                    db.execute("update objects set data=? where id=?", (serial(r), key))
                    counts["references"] += 1
                else:
                    for f in r["manifest"]["files"]:
                        if not f["excluded"]:
                            require(
                                digest_file(root / r["path"] / f["path"])
                                == f["sha256"],
                                "快照内容变化",
                            )
                    counts["snapshots"] += 1
            counts["projects"] += 1
        db.execute("delete from controllers")
        db.execute("update authorities set dead=1")
        db.execute("update request_pool set state='unknown' where state='active'")
        require(not db.execute("pragma foreign_key_check").fetchall(), "外键检查失败")
    report(root, "migration-native.json", dict(counts=counts, at=now()))
    print("native", counts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["stage", "verify", "prepare", "references"])
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--distro", default="Ubuntu")
    parser.add_argument("--user", required=True)
    parser.add_argument("--source", default="~/research-hub")
    a = parser.parse_args()
    a.target = a.target.absolute()
    require(
        os.name == "nt"
        and a.target.resolve() == a.target
        and a.target.name == "hub"
        and not a.target.is_relative_to(BASE)
        and len(a.target.parts) >= 3,
        "请使用专属数据根",
    )
    require(not (a.target / ".yanxu-windows").exists(), "迁移目标已经启用")
    if a.action == "stage":
        stage(a)
    elif a.action == "verify":
        source = json.loads(
            (a.target / "migration-source.json").read_text(encoding="utf8")
        )
        live = inventory(a, "stat")
        expected = {k: v[:2] if v else None for k, v in source.items()}
        changed = [
            k
            for k in set(expected) | set(live)
            if k not in live or k not in expected or expected[k] != live[k]
        ]
        print("changed", len(changed), Counter(k.split("/")[0] for k in changed))
        require(not changed, "源目录已变化，请重新同步")
    elif a.action == "references":
        references(a.target)
    else:
        histories = json.loads(
            subprocess.check_output(wsl(a, "history"), stderr=subprocess.DEVNULL)
        )
        report(a.target / "state", "history.json", histories)
        print("legacy messages", sum(len(row) for row in histories.values()))
        prepare(a.target)


if __name__ == "__main__":
    main()
