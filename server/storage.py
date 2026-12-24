"""操作幂等、审计与按项目隔离的数据访问。"""

import contextlib
import datetime as dt
import hashlib
import json
import os
import sqlite3
import threading
import time
import uuid
from pathlib import Path

from . import pool
from .gitstore import Repo, ident
from .rules import require, serial
from .safety import scrub

SPACE_RESERVE = 4 * 1024 * 1024


def now():
    return (
        dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    )


def uid(prefix):
    return prefix + "_" + uuid.uuid4().hex[:16]


def secure_hash(s):
    return hashlib.sha256(s.encode()).hexdigest()


def disk_used(root):
    total = 0
    for base, dirs, files in os.walk(root, followlinks=False):
        for name in files:
            try:
                st=(Path(base)/name).lstat()
                total += st.st_size if os.name=="nt" else st.st_blocks * 512
            except FileNotFoundError:
                pass
    return total


class Store:
    def __init__(self, root, limit, sql, companion=None, *, reserve=0):
        from .limits import ADMISSION_DDL

        self.root = Path(root).expanduser().resolve()
        self.limit = limit
        self.reserve=reserve
        self.host_reading=None
        self.companion = Path(companion).expanduser().resolve() if companion else None
        if self.companion:
            require(
                not self.companion.is_relative_to(self.root)
                and not self.root.is_relative_to(self.companion),
                "运行根与测试根不得重叠",
                "SCOPE_DENIED",
            )
        self.writer = threading.RLock()
        self.root.mkdir(exist_ok=True, mode=0o700, parents=True)
        require(
            (os.name=="nt" and not self.root.is_junction()) or
            (os.name!="nt" and self.root.stat().st_uid == os.getuid() and not self.root.stat().st_mode & 0o022),
            "数据根需归当前用户所有，不能允许其他用户写入",
            "SCOPE_DENIED",
        )
        for d in ["state", "projects", "traces", "reports", "backups", "imports"]:
            p = self.root / d
            require(not p.is_symlink() and not (os.name=="nt" and p.is_junction()), "数据根下有外部链接", "SCOPE_DENIED")
            p.mkdir(exist_ok=True, mode=0o700)
        self.file = self.root / "state/hub.db"
        require(not self.file.is_symlink(), "数据库不得是链接", "SCOPE_DENIED")
        with contextlib.closing(self.connect()) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            require(version <= 2, "程序版本早于数据库，请更新程序")
            db.executescript(
                "BEGIN IMMEDIATE;\n"
                + sql
                + "\n"
                + pool.DDL
                + "\n"
                + ADMISSION_DDL
                + "\nPRAGMA user_version="
                + str(version or 1)
                + ";\nCOMMIT;"
            )

    def upgrade_web(self):
        """持有服务锁后调用。旧版不认识的授权字段不能回落到 v1 派发规则。"""
        from .backup import snapshot

        with self.tx() as db:
            if db.execute("PRAGMA user_version").fetchone()[0] == 2:
                return
            has_data = bool(db.execute("SELECT count(*) FROM projects").fetchone()[0])
        if has_data:
            target = self.root / "backups" / (uid("before_v02") + ".zip")
            meta = snapshot(self, target)
            require(not meta["external"], "存在未纳入备份的大文件，迁移已中止，请先核对外部资产")
            target.with_suffix(".sha256").write_text(meta["sha256"] + "  " + target.name + "\n")
        with self.tx(True) as db:
            db.execute("UPDATE authorities SET dead=1")
            db.execute("DELETE FROM controllers")
            for (pid,) in db.execute("SELECT id FROM projects").fetchall():
                c = Context(self, db, pid, {"actor": "migration", "role": "system"}, uid("migrate"))
                for r in c.items("round", status="approved"):
                    if not r.get("approval_hash"):
                        c.update(r, status="revoked", reason="旧版轮次无逐项授权，请重新提交")
                        for task in c.items("task", round=r["id"], status="queued"):
                            c.update(task, status="cancelled", reason="旧版授权已撤销")
                c.event("migration.v02", pid, version=2)
            db.execute("PRAGMA user_version=2")

    def connect(self):
        db = sqlite3.connect(self.file, timeout=12, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=12000")
        db.execute("PRAGMA trusted_schema=OFF")
        return db

    @contextlib.contextmanager
    def tx(self, write=False):
        with self.writer if write else contextlib.nullcontext():
            with contextlib.closing(self.connect()) as con:
                con.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                try:
                    yield con
                    con.commit()
                except BaseException:
                    con.rollback()
                    raise

    def disk_status(self,used=None):
        from .disk_policy import host_disk, available
        if self.reserve and (not self.host_reading or time.monotonic()-self.host_reading[0]>5):
            self.host_reading=(time.monotonic(),host_disk())
        host=self.host_reading[1] if self.host_reading else {}
        if used is None:
            used=0 if self.limit is None else disk_used(self.root)+(disk_used(self.companion) if self.companion else 0)
        return available(self.root,self.limit,used,self.reserve,host)

    def space(self, needed=0):
        if os.name=="nt" and self.limit is None and needed:
            stats=self.disk_status()
            require(stats["remaining"]>=needed+SPACE_RESERVE,"空间不足，已停止新建大文件","DISK_BUDGET")
            return stats
        extra=disk_used(self.companion) if self.companion and self.companion.exists() else 0
        used=disk_used(self.root)+extra
        stats=self.disk_status(used)
        if needed:
            require(stats["remaining"]>=needed+SPACE_RESERVE,"空间不足，已停止新建大文件","DISK_BUDGET")
        return {**stats,"used":used,"companion":extra}

    def project_dir(self, project):
        base = self.root / "projects" / ident(project)
        require(
            not base.is_symlink()
            and not base.parent.is_symlink()
            and base.resolve().parent == self.root / "projects",
            "不能访问外部工作区",
            "SCOPE_DENIED",
        )
        return base


class Context:
    def __init__(self, store, con, project, auth, request):
        self.store = store
        self.db = con
        self.pid = project
        self.auth = auth
        self.actor = auth["actor"]
        self.request = request
        self.cause = None

    @property
    def repo(self):
        return Repo(self.store.project_dir(self.pid))

    def one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def project(self):
        row = self.one("SELECT * FROM projects WHERE id=?", (self.pid,))
        require(row, "项目不存在", "NOT_FOUND")
        return self.unpack(row)

    def create_project(self, name, goal, data):
        ts = now()
        self.db.execute(
            "INSERT INTO projects VALUES(?,?,?,?,1,?,?,?)",
            (self.pid, name, goal, serial(data), ts, ts, self.actor),
        )
        return self.project()

    @staticmethod
    def unpack(row):
        values = dict(row)
        return {**json.loads(values.pop("data")), **values}

    def save_project(self, fields, expected):
        p = self.project()
        self.check(p, expected)
        orig = json.loads(self.one("SELECT data FROM projects WHERE id=?", (self.pid,))[0])
        updated = {**orig, **fields}
        self.db.execute(
            "UPDATE projects SET data=?,revision=revision+1,updated=?,editor=? WHERE id=?",
            (serial(updated), now(), self.actor, self.pid),
        )
        return self.project()

    def check(self, obj, expected):
        require(
            type(expected) is int and obj["revision"] == expected,
            "内容有更新，请重新预览",
            "STALE_REVISION",
            current_revision=obj["revision"],
            id=obj["id"],
        )

    def create(self, kind, data, key=None):
        key = ident(key or uid(kind))
        ts = now()
        self.db.execute(
            "INSERT INTO objects VALUES(?,?,?,?,1,?,?,?)",
            (key, self.pid, kind, serial(data), ts, ts, self.actor),
        )
        return self.get(key, kind)

    def get(self, key, kind=None, rev=None):
        row = self.one("SELECT * FROM objects WHERE project=? AND id=?", (self.pid, ident(key)))
        require(
            row and (not kind or kind == row["kind"]), "对象不存在或不在当前项目", "SCOPE_DENIED"
        )
        o = self.unpack(row)
        if rev is not None:
            self.check(o, rev)
        return o

    def items(self, kind, **filters):
        rows = self.db.execute(
            "SELECT * FROM objects WHERE project=? AND kind=? ORDER BY rowid", (self.pid, kind)
        )
        return [v for v in map(self.unpack, rows) if all(v.get(k) == x for k, x in filters.items())]

    def update(self, obj, **fields):
        require(
            obj["kind"]
            not in ("validation_scope","validation","allocation","memory", "snapshot", "checkpoint", "report", "evidence", "message", "reconstruction_manifest"),
            "历史记录只允许追加",
            "SCOPE_DENIED",
        )
        row = self.one("SELECT data FROM objects WHERE project=? AND id=?", (self.pid, obj["id"]))
        require(row, "对象越界", "SCOPE_DENIED")
        body = {**json.loads(row["data"]), **fields}
        n = self.db.execute(
            "UPDATE objects SET data=?,revision=revision+1,updated=?,editor=? "
            "WHERE id=? AND project=? AND revision=?",
            (serial(body), now(), self.actor, obj["id"], self.pid, obj["revision"]),
        ).rowcount
        require(n, "对象版本已改变", "STALE_REVISION")
        return self.get(obj["id"])

    def edges(self):
        return list(
            map(
                self.unpack,
                self.db.execute("SELECT * FROM edges WHERE project=? ORDER BY rowid", (self.pid,)),
            )
        )

    def edge(self, parent, child, data):
        self.db.execute(
            "INSERT INTO edges VALUES(?,?,?,?,?,?,?)",
            (uid("edge"), self.pid, parent, child, serial(data), now(), self.actor),
        )

    def event(self, topic, target=None, **details):
        row = self.db.execute(
            "INSERT INTO events(project,topic,target,data,request,actor,cause,created) VALUES(?,?,?,?,?,?,?,?)",
            (
                self.pid,
                topic,
                target,
                serial(scrub(details)),
                self.request,
                self.actor,
                self.cause,
                now(),
            ),
        )
        self.cause = row.lastrowid
        return self.cause

    def cutoff(self):
        return self.one("SELECT coalesce(max(seq),0) FROM events WHERE project IS ?", (self.pid,))[
            0
        ]

    def checkpoint(self, trigger, commit, **fields):
        seq = self.event(
            "checkpoint." + trigger,
            fields.get("variant") or fields.get("work") or fields.get("task"),
            commit=commit,
            **{k: v for k, v in fields.items() if k not in ("manifest", "private")},
        )
        item = self.create("checkpoint", dict(trigger=trigger, commit=commit, event=seq, **fields))
        return item

    def summarize(self, idea, text, category, event=None, **meta):
        if event:
            old = self.one(
                "SELECT id FROM objects WHERE project=? AND kind='memory' AND json_extract(data,'$.event')=?",
                (self.pid, event),
            )
            if old:
                return self.get(old["id"])
        return self.create(
            "memory", dict(idea=idea, text=scrub(text), category=category, event=event, **meta)
        )

    def writer_for(self, variant):
        for row in self.db.execute(
            "SELECT actor,scope FROM authorities WHERE project=? AND expires>? AND dead=0",
            (self.pid, time.time()),
        ):
            scope = json.loads(row["scope"])
            if scope.get("variant") == variant and "variant.save" in scope["actions"]:
                return row["actor"]
        return None

    def require_human(self):
        require(self.auth["role"] == "human", "此操作须由研究者在可信界面确认", "SCOPE_DENIED")
