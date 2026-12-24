"""重建输出按项目、Idea 和独立的模型/数据组管理。审批和删除分开提交。"""

import os
import re
import time
from pathlib import Path

from . import reconstruction_files as disk
from .ideas import field
from .rules import Problem, fingerprint, require
from .storage import now, uid

GROUP = ("series", "idea", "model", "dataset", "split")
AVAILABLE = ("ready", "current", "blocked")
FAILURES = (Problem, OSError, ValueError, TypeError, KeyError, RecursionError)


def _text(a, name, optional=False):
    value = field(a, name, 96, optional).strip()
    require(
        not re.search(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", value), "名称中不能有控制符"
    )
    return value


def _public(r):
    return {k: r[k] for k in ("id", "number", "version", "count", "bytes", "digest")}


def _range(c, new):
    group = {k: new[k] for k in GROUP}
    rows = c.items("reconstruction", **group)
    require(
        not any(
            r["id"] != new["id"]
            and (r["status"] == "cleaning" or (r["number"] > new["number"] and r.get("approval")))
            for r in rows
        ),
        "同组正在核验或已确认过更新的结果，请重新查看",
        "STALE_REVISION",
    )
    older = [
        _public(r)
        for r in rows
        if r["number"] < new["number"] and r["status"] in AVAILABLE and not r.get("protected")
    ]
    return {
        **group,
        "keep": _public(new),
        "older": older,
        "bytes": sum(r["bytes"] for r in older),
        "count": sum(r["count"] for r in older),
    }


def _require_owner(c, idea):
    require(
        c.auth["role"] == "human"
        or (
            c.auth.get("transport") == "t3-mcp"
            and c.auth["role"] == "agent"
            and c.auth["idea"] == idea
        ),
        "仅研究者或本 Idea 主会话可登记输出",
        "SCOPE_DENIED",
    )


def local_paths(store, resources, pid, key):
    output = store.root / disk.relative(pid, key) / "output"
    helper = resources / "reconstruct.py"
    distro = os.environ.get("WSL_DISTRO_NAME")

    def windows(path):
        if os.name=="nt":
            return str(path)
        parts = path.parts
        if len(parts) >= 3 and parts[1] == "mnt" and re.fullmatch("[a-z]", parts[2]):
            return parts[2].upper() + ":\\" + "\\".join(parts[3:])
        if distro and re.fullmatch(r"[\w.-]+", distro):
            return "\\\\wsl.localhost\\" + distro + "\\" + "\\".join(parts[1:])
        return ""

    return {
        "output": str(output),
        "windows": windows(output),
        "helper": str(helper),
        "windows_helper": windows(helper),
    }


class Reconstructions:
    def reconstruction_prepare(self, c, a):
        idea = c.get(a["idea"], "idea")
        _require_owner(c, idea["id"])
        require(
            not c.project()["stopped"] and idea["status"] == "active", "请先恢复项目并激活 Idea"
        )
        key = uid("recon")
        if a.get("series"):
            require(set(a) <= {"series", "idea", "version"}, "续版不能更改所属模型、数据集或划分")
            first = c.get(a["series"], "reconstruction")
            require(not first.get("task"), "受管实验的下一版请从同一方案提出实验轮次")
            require(
                first["series"] == first["id"] and first["idea"] == idea["id"],
                "请使用当前 Idea 的组编号",
                "SCOPE_DENIED",
            )
            group = {k: first[k] for k in GROUP}
        else:
            require(
                set(a) <= {"idea", "model", "dataset", "split", "version"},
                "不接受自定义路径或清理目标",
            )
            group = dict(
                series=key,
                idea=idea["id"],
                **{k: _text(a, k) for k in ("model", "dataset", "split")},
            )
        space = c.store.space(65536)
        row = self._allocate_output(c, group, key, _text(a, "version", True))
        result = dict(row, remaining=space["remaining"])
        if c.auth["role"] == "human":
            result["local"] = local_paths(c.store, self.resources, c.pid, key)
        elif os.name=="nt":
            result["windows_output"]=str(c.store.root/row["path"])
        elif c.store.root.is_relative_to(Path.home()):
            result["home_relative_output"] = (
                (c.store.root / row["path"]).relative_to(Path.home()).as_posix()
            )
        return result

    def allocate_task_output(self, c, t):
        # 不同候选、数据内容、评估口径和方案互不替换。同一方案允许换代码版本或权重。
        scope = fingerprint(
            {
                k: t[k]
                for k in (
                    "idea",
                    "variant",
                    "dataset",
                    "dataset_blob",
                    "split",
                    "protocol",
                    "config",
                    "seed",
                )
            }
        )
        previous = c.items("reconstruction", task_group=scope)
        key = uid("recon")
        group = dict(
            series=previous[0]["series"] if previous else key,
            model=previous[0]["model"] if previous else c.get(t["variant"], "variant")["name"],
            idea=t["idea"],
            dataset=t["dataset"],
            split=t["split"],
        )
        return self._allocate_output(
            c,
            group,
            key,
            "",
            task=t["id"],
            task_group=scope,
            variant=t["variant"],
            commit=t["commit"],
        )

    def _allocate_output(self, c, group, key, label, **origin):
        rows = c.items("reconstruction", **group)
        number = len(rows) + 1
        version = label or "V" + str(number)
        require(
            not any(r["version"] == version for r in rows), "同组版本名已存在，请给本次运行另起名称"
        )
        disk.allocate(c.store, c.pid, key, external=not origin)
        row = c.create(
            "reconstruction",
            dict(
                **group,
                **origin,
                number=number,
                version=version,
                status="waiting",
                path=(disk.relative(c.pid, key) / "output").as_posix(),
                count=0,
                bytes=0,
            ),
            key,
        )
        c.event("reconstruction.prepared", key, series=group["series"], version=version)
        return row

    def reconstruction_files(self, c, a):
        c.require_human()
        r = c.get(a["id"], "reconstruction")
        files = (
            c.get(r["manifest"], "reconstruction_manifest")["files"] if r.get("manifest") else []
        )
        offset = a.get("offset", 0)
        require(type(offset) is int and 0 <= offset <= len(files), "无效的文件页码")
        return {
            "items": [
                {k: v for k, v in f.items() if k != "stamp"} for f in files[offset : offset + 100]
            ],
            "total": len(files),
        }

    def reconstruction_review(self, c, a):
        new = c.get(a["id"], "reconstruction", a["revision"])
        _require_owner(c, new["idea"])
        if getattr(c.store,"autonomous",False):
            if not a.get("request_cleanup"):
                return new
            c.require_human()
            require(_range(c,new)["older"],"没有可清理的旧成果")
        return self._request_reconstruction(c, new)

    def _request_reconstruction(self, c, new):
        require(
            new["status"] in ("ready", "blocked") and not new.get("protected"),
            "此版本还未通过核验或已经处理",
        )
        scope = _range(c, new)
        for d in c.items("decision", subject=new["id"], type="reconstruction", status="pending"):
            if (
                d["expires"] > time.time()
                and d["details"] == scope
                and d["subject_rev"] == new["revision"]
            ):
                return d
            c.update(d, status="expired")
            c.event("decision.expired", d["id"], idea=new["idea"])
        return self._decision(
            c,
            "reconstruction",
            new["id"],
            ("单独确认删除旧评价结果 · " if getattr(c.store,"autonomous",False) else "确认重建可用 · ") + new["version"],
            scope,
            new["idea"],
            new["revision"],
        )

    def approve_reconstruction(self, c, d, a):
        c.require_human()
        new = c.get(d["subject"], "reconstruction", d["subject_rev"])
        require(a.get("usable") == new["id"], "必须明确确认这一版重建可用", "SCOPE_DENIED")
        require(
            new["status"] in ("ready", "blocked")
            and new["idea"] == d["idea"]
            and _range(c, new) == d["details"],
            "待清理版本已变，请重新核对",
            "STALE_REVISION",
        )
        # 这里只登记意图。decision.apply 的事务（含回执）成功提交后，后台才可处理。
        c.update(new, status="cleaning", approval=d["id"], reason="")
        c.event("reconstruction.approved", new["id"], decision=d["id"], count=d["details"]["count"])

    def _collect_reconstruction(self, pid, key, task):
        if task:
            with self.store.tx() as db:
                c = self.sysctx(db, pid)
                t = c.get(task, "task")
                if t["status"] in ("leased", "running", "unknown"):
                    return
                require(
                    t["status"] == "succeeded"
                    and t.get("exit") == 0
                    and not t.get("cancel_requested")
                    and t.get("reconstruction") == key
                    and t.get("evaluation_files")
                    and c.get(t["post"], "checkpoint")["status"] == "succeeded",
                    "受管实验未成功完成，保留旧结果",
                )
            files = disk.collect_task(self.store, pid, key, t["evaluation_files"])
        else:
            files = disk.collect(self.store, pid, key)
        if files is None:
            return
        digest = fingerprint(files)
        with self.store.tx(True) as db:
            c = self.sysctx(db, pid)
            new = c.get(key, "reconstruction")
            if new["status"] != "waiting":
                return
            manifest = c.create("reconstruction_manifest", dict(version=key, files=files))
            new = c.update(
                new,
                status="ready",
                finished=now(),
                manifest=manifest["id"],
                digest=digest,
                count=len(files),
                bytes=sum(f["bytes"] for f in files),
            )
            c.event(
                "reconstruction.ready", key, count=len(files), bytes=new["bytes"], digest=digest
            )
            if getattr(c.store,"autonomous",False):
                c.event("reconstruction.delivered",key,idea=new["idea"],deleted=False)
                return
            try:
                self._request_reconstruction(c, new)
            except Problem as exc:
                if exc.code != "STALE_REVISION":
                    raise
                c.update(new, reason=exc.message)

    def _retire_reconstructions(self, pid, key):
        def approved(c):
            new = c.get(key, "reconstruction")
            d = c.get(new["approval"], "decision")
            require(
                new["status"] == "cleaning"
                and d["status"] == "approved"
                and d["type"] == "reconstruction"
                and d["subject"] == key
                and d["signature"] == fingerprint(d["details"])
                and _range(c, new) == d["details"],
                "确认范围已变化，保留结果",
                "STALE_REVISION",
            )
            return new, d

        with self.store.tx() as db:
            c = self.sysctx(db, pid)
            new, d = approved(c)
            resume = new.get("deleting") == d["signature"]
            versions = []
            for item in [d["details"]["keep"], *d["details"]["older"]]:
                row = c.get(item["id"], "reconstruction")
                manifest = c.get(row["manifest"], "reconstruction_manifest")
                require(manifest["version"] == row["id"], "清单不属于本版")
                if os.name=="nt" and row.get("windows_stamps"):
                    item=dict(item,windows_stamps=row["windows_stamps"])
                versions.append((item, manifest["files"]))

        def before_delete():
            with self.store.tx(True) as db:
                c = self.sysctx(db, pid)
                row, decision = approved(c)
                require(decision["id"] == d["id"], "清理决定已改变", "STALE_REVISION")
                if not resume:
                    c.update(row, deleting=d["signature"])

        removed = disk.retire(self.store, pid, versions, before_delete, resume=resume)
        with self.store.tx(True) as db:
            c = self.sysctx(db, pid)
            new = c.get(key, "reconstruction")
            for item, _ in versions[1:]:
                old = c.get(item["id"], "reconstruction")
                c.update(old, status="cleaned", replaced_by=key, cleaned=now(), reason="")
                for pending in c.items(
                    "decision", status="pending", subject=old["id"], type="reconstruction"
                ):
                    c.update(pending, status="expired")
                    c.event("decision.expired", pending["id"], idea=old["idea"])
            c.update(new, status="current", removed=removed, deleting=False, confirmed=d["decided"])
            c.event(
                "reconstruction.completed",
                key,
                decision=d["id"],
                bytes=removed,
                count=d["details"]["count"],
                older=[v["id"] for v, _ in versions[1:]],
            )

    def reconstruction_tick(self):
        # 大文件散列在独立线程中计算，不持有数据库写锁或占用调度循环。
        with self.store.tx() as db:
            todo = db.execute(
                "SELECT project,id,json_extract(data,'$.status'),json_extract(data,'$.task') FROM objects "
                "WHERE kind='reconstruction' AND json_extract(data,'$.status') IN ('waiting','cleaning') "
                "ORDER BY rowid"
            ).fetchall()
        for pid, key, state, task in todo:
            try:
                if state == "waiting":
                    self._collect_reconstruction(pid, key, task)
                else:
                    self._retire_reconstructions(pid, key)
            except FAILURES as exc:
                with self.store.tx(True) as db:
                    c = self.sysctx(db, pid)
                    row = c.get(key, "reconstruction")
                    if row["status"] != state:
                        continue
                    status = "failed" if state == "waiting" else "blocked"
                    reason = (
                        exc.message if isinstance(exc, Problem) else "文件缺失、链接异常或回执无效"
                    )
                    protected = exc.extra.get("protected") if isinstance(exc, Problem) else None
                    if protected and protected != key:
                        old = c.get(protected, "reconstruction")
                        c.update(
                            old,
                            status="preserved",
                            protected=True,
                            reason="登记后发生变化，整版保留，不再自动清理",
                        )
                        c.event("reconstruction.preserved", protected, decision=row.get("approval"))
                        for pending in c.items(
                            "decision", status="pending", subject=protected, type="reconstruction"
                        ):
                            c.update(pending, status="expired")
                            c.event("decision.expired", pending["id"], idea=old["idea"])
                        reason += "。异常旧版已保留，可重新提交验收"
                    elif protected:
                        reason += "。本版已保留，请分配新版本重新生成"
                    if row.get("deleting"):
                        reason += "。清理已中止，请核对剩余文件"
                    c.update(row, status=status, reason=reason, protected=protected == key)
                    c.event("reconstruction." + status, key, reason=reason)
