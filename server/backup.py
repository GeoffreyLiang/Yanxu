"""离线一致性备份、空目录恢复以及完整性回查。不覆盖已有目录。"""

import contextlib
import json
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path

from .gitstore import Repo, git, ident
from .rules import require, serial
from .safety import digest_file
from .storage import now


def snapshot(store, destination, asset_cap=32 << 20):
    dst = Path(destination).resolve()
    require(not dst.exists(), "不覆盖已有备份")
    require(dst.parent.is_dir(), "备份目录不存在")
    seen = {}
    missing = []
    with store.writer, contextlib.closing(store.connect()) as source:
        require(
            not source.execute(
                "SELECT id FROM objects WHERE kind='task' AND json_extract(data,'$.status') IN ('leased','running','unknown')"
            ).fetchone(),
            "请先停止并核实所有受管任务",
        )
        require(
            not source.execute(
                "SELECT id FROM objects WHERE kind='batch' AND json_extract(data,'$.status') IN ('active','stopping')"
            ).fetchone(),
            "需先撤销或完成活动批次",
        )
        store.space(2 * store.file.stat().st_size + 2**20)
        with tempfile.TemporaryDirectory(dir=store.root / "state") as tmp:
            copied = Path(tmp) / "hub.db"
            with contextlib.closing(sqlite3.connect(copied)) as db:
                source.backup(db)
                db.execute("PRAGMA secure_delete=ON")
                db.execute("DELETE FROM controllers")
                db.execute("DELETE FROM authorities")
                db.execute(
                    "UPDATE objects SET data=json_remove(data,'$.session_key') WHERE kind='binding'"
                )
                db.execute(
                    "UPDATE objects SET data=json_remove(data,'$.details.session_key') "
                    "WHERE kind='decision' AND json_extract(data,'$.type')='link' AND json_extract(data,'$.status')='pending'"
                )
                db.execute("UPDATE objects SET data=json_remove(data,'$.lease') WHERE kind='task'")
                db.execute("UPDATE objects SET data=json_remove(data,'$.local_source') WHERE kind='local_import'")
                db.commit()
                db.execute("VACUUM")
                require(
                    db.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "快照数据库无效"
                )
            entries = [(copied, "state/hub.db")]
            for area in ("projects", "reports", "traces"):
                for path in sorted((store.root / area).rglob("*")):
                    require(not path.is_symlink(), "发现外链，停止备份", "SCOPE_DENIED")
                    if not path.is_file():
                        continue
                    parts = path.relative_to(store.root).parts
                    rel = "/".join(parts)
                    if len(parts) > 3 and parts[2] == "assets" and path.stat().st_size > asset_cap:
                        missing.append(
                            {"path": rel, "bytes": path.stat().st_size, "sha256": digest_file(path)}
                        )
                        continue
                    if (
                        len(parts) == 5
                        and parts[2] == "runs"
                        and path.name in ("owner.json", "job.json", "go.json", "spawn", "stop")
                    ):
                        continue
                    if len(parts) == 5 and parts[2] == "runs" and path.name == "result.json":
                        clean = Path(tmp) / (parts[3] + ".json")
                        data = json.loads(path.read_text())
                        data.pop("marker", None)
                        clean.write_text(serial(data), encoding="utf8")
                        path = clean
                    entries.append((path, rel))
            entry_size = sum(x.stat().st_size for x, _ in entries)
            store.space(entry_size + (4 << 20))
            with zipfile.ZipFile(dst, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
                for path, rel in entries:
                    seen[rel] = {
                        "bytes": path.stat().st_size,
                        "sha256": digest_file(path),
                        "mode": path.stat().st_mode & 0o777,
                    }
                    z.write(path, rel)
                data = {
                    "format": "research-local-v1",
                    "created": now(),
                    "files": seen,
                    "external": missing,
                    "projects": source.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
                    "events": source.execute("SELECT COUNT(*) FROM events").fetchone()[0],
                }
                z.writestr("CATALOG.json", serial(data))
    return {
        "sha256": digest_file(dst),
        "projects": data["projects"],
        "events": data["events"],
        "files": len(seen),
        "external": missing,
    }


def safe_entry(name):
    parts = name.split("/")
    require(
        not any(x in ("", ".", "..") or "\\" in x or ":" in x or "\0" in x for x in parts),
        "备份含越界路径",
        "SCOPE_DENIED",
    )
    require(
        parts[0] in ("projects", "reports", "traces") or parts == ["state", "hub.db"],
        "备份区域无效",
    )


def restore(archive, destination, expected_digest, capacity):
    archive = Path(archive)
    dest = Path(destination).resolve()
    require(not dest.exists() and dest.parent.is_dir(), "仅恢复到不存在的新目录")
    require(digest_file(archive) == expected_digest, "备份摘要不匹配")
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) and "CATALOG.json" in names, "备份目录异常")
        require(
            sum(i.file_size for i in z.infolist()) + 4 * 1024 * 1024 < capacity, "恢复超出磁盘预算"
        )
        catalog = json.loads(z.read("CATALOG.json"))
        require(
            catalog["format"] == "research-local-v1"
            and set(catalog["files"]) == set(names) - {"CATALOG.json"},
            "清单与内容不同",
        )
        for name in catalog["files"]:
            safe_entry(name)
        dest.mkdir(mode=0o700)
        for name, meta in catalog["files"].items():
            f = dest / name
            f.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, f.open("xb") as out:
                shutil.copyfileobj(src, out)
            require(digest_file(f) == meta["sha256"], "恢复文件校验失败")
            f.chmod((meta["mode"] & 0o700) | 0o400)
    for key in ("state", "projects", "reports", "traces", "backups", "imports"):
        (dest / key).mkdir(exist_ok=True, mode=0o700)
    missing = list(catalog["external"])
    with contextlib.closing(sqlite3.connect(dest / "state/hub.db")) as db:
        require(
            db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            and not db.execute("PRAGMA foreign_key_check").fetchall(),
            "恢复数据库校验失败",
        )
        counts = {
            k: db.execute("SELECT COUNT(*) FROM objects WHERE kind=?", (k,)).fetchone()[0]
            for k in ("asset", "decision", "report", "checkpoint")
        }
        for pid, data in db.execute("SELECT id,data FROM projects"):
            repo = Repo(dest / "projects" / ident(pid))
            for k in ("trees", "runs", "assets", "works", "manifests"):
                (repo.root / k).mkdir(exist_ok=True, mode=0o700)
            for k in (
                "refs/heads",
                "refs/tags",
                "objects/info",
                "objects/pack",
                "branches",
                "info",
            ):
                (repo.repo / k).mkdir(exist_ok=True, parents=True)
            for wt in (repo.repo / "worktrees").glob("*"):
                name = ident(wt.name)
                tree = repo.trees / name
                tree.mkdir(exist_ok=True)
                (tree / ".git").write_text("gitdir: " + str(wt) + "\n")
                (wt / "gitdir").write_text(str(tree / ".git") + "\n")
                repo.inspect(name)
            git(repo.repo, "fsck", "--full", "--no-reflogs")
            obj = json.loads(data)
            repo.verify_original(obj.get("manifest"))
            for (info,) in db.execute(
                "SELECT data FROM objects WHERE project=? AND kind IN ('checkpoint','work','variant')",
                (pid,),
            ):
                commit = json.loads(info).get("commit")
                if commit:
                    git(repo.repo, "cat-file", "-e", commit + "^{commit}")
            for (info,) in db.execute(
                "SELECT data FROM objects WHERE project=? AND kind='asset'", (pid,)
            ):
                obj = json.loads(info)
                if obj["commit"]:
                    continue
                file = repo.root / "assets" / obj["location"]
                if (not file.is_file() or digest_file(file) != obj["digest"]) and not any(
                    x["path"] == file.relative_to(dest).as_posix() for x in missing
                ):
                    missing.append(
                        {"path": file.relative_to(dest).as_posix(), "sha256": obj["digest"]}
                    )
        db.execute(
            "UPDATE projects SET data=json_set(data,'$.paused',json('true')), revision=revision+1, updated=?,editor='restore'",
            (now(),),
        )
        db.execute(
            "UPDATE objects SET data=json_set(data,'$.active',json('false')) WHERE kind='binding'"
        )
        db.execute(
            "UPDATE objects SET data=json_set(data,'$.status','expired') WHERE kind='decision' "
            "AND json_extract(data,'$.status')='pending' AND json_extract(data,'$.type') IN ('link','control','batch','reconstruction','local_import')"
        )
        db.execute(
            "UPDATE objects SET data=json_set(json_remove(data,'$.local_source'),'$.status','unavailable',"
            "'$.reason','备份不含导入目录，需重新导入') WHERE kind='local_import'"
        )
        # 新目录中的文件不是获批时的原件。保留清单供核对，不重放旧库的清理意图。
        db.execute(
            "UPDATE objects SET data=json_set(data,'$.status','preserved','$.reason','备份恢复的结果不参与自动清理') "
            "WHERE kind='reconstruction' AND json_extract(data,'$.status') IN ('waiting','ready','cleaning','blocked','current')"
        )
        db.execute(
            "UPDATE objects SET data=json_set(json_remove(data,'$.run','$.payload_hash'),'$.status','queued','$.retry_after',0) "
            "WHERE kind IN ('delivery','phone_delivery') AND json_extract(data,'$.status') IN ('sent','withdraw')"
        )
        db.execute(
            "UPDATE objects SET data=json_set(data,'$.status','cancelled','$.reason','恢复后请重新关联') "
            "WHERE kind='wake' AND json_extract(data,'$.status') IN ('queued','sending')"
        )
        db.commit()
        counts["events"] = db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        require(counts["events"] == catalog["events"], "事件数量不匹配")
    return {"integrity": "ok", "paused": True, "counts": counts, "external": missing}
