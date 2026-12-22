"""单一调度者与可恢复的 CPU 执行器。进程不以名称或未核对的 PID 为准。"""

import json
import math
import secrets
import subprocess
import time

from .policies import effective
from .rules import ACTIVE, TERMINAL, Problem, fingerprint, hit_target, require, serial
from .safety import digest_file, scrub
from .storage import Context, now, uid
from .worker import atomic, owned, read


def expires(c):
    return c.one("SELECT coalesce(max(expires),0) FROM controllers WHERE project=?", (c.pid,))[0]


def grant_until(c, task):
    if task.get("grant_binding"):
        return float("inf") if c.get(task["grant_binding"], "binding")["active"] else 0
    if not task.get("grant_actor"):
        return float("inf")
    row = c.one(
        "SELECT expires FROM authorities WHERE project=? AND actor=? AND dead=0",
        (c.pid, task["grant_actor"]),
    )
    return row[0] if row else 0


def valid_until(c, task):
    if task.get("batch"):
        batch = c.get(task["batch"], "batch")
        return min(batch["expires"], grant_until(c, task)) if batch["status"] == "active" else 0
    return min(expires(c), grant_until(c, task))


def job_dir(c, t):
    return c.repo.root / "runs" / t["id"]


def parse_output(folder):
    raw = folder / "stdout"
    require(raw.is_file() and raw.stat().st_size <= 1048576, "输出丢失或超限")
    data = json.loads(raw.read_text(encoding="utf8"))
    metrics = data.get("metrics")
    require(
        isinstance(metrics, dict)
        and 0 < len(metrics) <= 100
        and all(
            type(v) in (float, int) and math.isfinite(v) and isinstance(k, str) and len(k) < 101
            for k, v in metrics.items()
        ),
        "入口必须打印数值型 metrics 对象",
    )
    return metrics


def log_tail(folder, limit=700):
    result = []
    for name in ("stderr", "stdout"):
        path = folder / name
        if path.is_file():
            result.append(scrub(path.read_bytes()[:1048576].decode("utf8", "replace"))[:limit])
    return "\n".join(result)[:limit]


class Dispatch:
    def cancel(self, c, t, why):
        if t["status"] in TERMINAL:
            return t
        if t["status"] in ("queued", "waiting"):
            changed = c.update(t, status="cancelled", reason=why, finished=now(), seconds=0)
            c.checkpoint(
                "finish",
                t["commit"],
                task=t["id"],
                variant=t["variant"],
                status="cancelled",
                reason=why,
            )
        else:
            folder = job_dir(c, t)
            if folder.is_dir() and not folder.is_symlink():
                (folder / "stop").touch(exist_ok=True)
            changed = c.update(t, cancel_requested=True, reason=why + "，等待退出核实")
        c.event("task.cancel_requested", t["id"], reason=why)
        return changed

    def run_stop(self, c, a):
        c.require_human()
        scope = a["scope"]
        require(scope in ("all", "project", "task", "pause", "resume"), "停止范围无效")
        if scope == "all":
            stopped = []
            for row in c.db.execute("SELECT id,revision FROM projects").fetchall():
                other = Context(c.store, c.db, row["id"], c.auth, c.request)
                stopped.append(
                    self.run_stop(other, dict(scope="project", revision=row["revision"]))
                )
            return {"projects": stopped}
        p = c.project()
        if scope == "task":
            first = c.get(a["id"], "task", a["revision"])
            selected = {first["id"]}
            tasks = c.items("task")
            while True:
                new = {t["id"] for t in tasks if set(t.get("depends", [])) & selected} - selected
                if not new:
                    break
                selected |= new
            for t in tasks:
                if t["id"] in selected:
                    self.cancel(c, t, "取消任务树")
            return {
                "targets": sorted(selected),
                "pending": [
                    t["id"]
                    for t in c.items("task")
                    if t["id"] in selected and t["status"] in ACTIVE
                ],
            }
        c.check(p, a["revision"])
        updated = c.save_project(
            {
                "paused": scope != "resume",
                "stopped": scope == "project" or (scope == "pause" and p["stopped"]),
            },
            p["revision"],
        )
        if scope == "project":
            c.db.execute("DELETE FROM controllers WHERE project=?", (c.pid,))
            c.db.execute("UPDATE authorities SET dead=1 WHERE project=?", (c.pid,))
            for batch in c.items("batch", status="active"):
                c.update(batch, status="stopping", reason="项目已停止")
            for t in c.items("task"):
                if t["status"] not in TERMINAL:
                    self.cancel(c, t, "项目停止")
        c.event("control." + scope, c.pid, revision=updated["revision"])
        return {
            "revision": updated["revision"],
            "pending": [t["id"] for t in c.items("task") if t["status"] in ACTIVE],
        }

    def _lease(self, c, t, batch):
        self.dispatch_check(c, t, batch)
        marker = secrets.token_hex(24)
        args = t["command"]
        folder = job_dir(c, t)
        require(not folder.exists(), "同名启动现场已存在，需人工核对", "OUTCOME_UNKNOWN")
        folder.mkdir(mode=0o700)
        c.repo.export(t["commit"], folder / "src")
        files = {
            p.relative_to(folder / "src").as_posix(): digest_file(p)
            for p in (folder / "src").rglob("*")
            if p.is_file()
        }
        cp = c.checkpoint(
            "pre_run",
            t["commit"],
            task=t["id"],
            variant=t["variant"],
            status="frozen",
            inputs={
                k: t[k]
                for k in (
                    "dataset",
                    "dataset_blob",
                    "split",
                    "protocol",
                    "method",
                    "environment",
                    "weights",
                    "assets",
                    "seed",
                    "command",
                    "config",
                    "device",
                    "timeout",
                    "round",
                )
            },
            manifest=files,
        )
        job = {"marker": marker, "args": args, "timeout": t["timeout"]}
        output = None
        if t.get("evaluation_files"):
            output = self.allocate_task_output(c, t)
            job["output"] = str(c.store.root / output["path"])
            job["files"] = t["evaluation_files"]
        atomic(folder / "job.json", job)
        leased = c.update(
            t,
            status="leased",
            reconstruction=output["id"] if output else None,
            lease=marker,
            leased=time.time(),
            reason="等待执行器登记",
            pre=cp["id"],
            path="projects/" + c.pid + "/runs/" + t["id"],
            batch=batch["id"] if batch else None,
        )
        c.event("experiment.leased", t["id"], commit=t["commit"], checkpoint=cp["id"])
        p = c.project()
        if p.get("reproduction_variant") == t["variant"]:
            c.save_project({"reproduction": "running"}, p["revision"])
        return leased

    def _start(self, pid, tid):
        with self.store.tx(True) as db:
            c = self.sysctx(db, pid)
            t = c.get(tid, "task")
            if t["status"] != "leased":
                return
            folder = job_dir(c, t)
            if (
                t.get("cancel_requested")
                or valid_until(c, t) <= time.time()
                or c.project()["paused"]
            ):
                return self._finish(
                    c, t, {"exit": None, "reason": "cancelled", "seconds": 0, "marker": t["lease"]}
                )
            if any(
                (folder / f).exists() for f in ("owner.json", "go.json", "result.json", "spawn")
            ):
                return
            batch = c.get(t["batch"], "batch") if t.get("batch") else None
            try:
                self.dispatch_check(c, t, batch)
            except (ValueError, Problem, OSError):
                return self._finish(
                    c, t, {"exit": None, "reason": "cancelled", "seconds": 0, "marker": t["lease"]}
                )
            with (folder / "spawn").open("x") as f:
                f.write(now())
            try:
                child = subprocess.Popen(
                    ["/usr/bin/python3", "-I", "-B", str(self.worker_file)],
                    env={"RESEARCH_JOB": t["lease"], "LANG": "C.UTF-8", "PATH": "/usr/bin:/bin"},
                    cwd=folder,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                self.processes[t["id"]] = child
                c.event("worker.spawned", tid)
            except OSError:
                self._finish(
                    c,
                    t,
                    {"exit": None, "reason": "environment", "seconds": 0, "marker": t["lease"]},
                )

    def _finish(self, c, t, result):
        require(
            result["marker"] == t["lease"] and t["status"] in ACTIVE,
            "执行器令牌无效",
            "SCOPE_DENIED",
        )
        folder = job_dir(c, t)
        why = result["reason"]
        status = "cancelled" if why in ("expired", "cancelled") else "failed"
        metrics = {}
        note = {
            "cancelled": "已按要求停止",
            "expired": "交互或批次授权已结束",
            "timeout": "达到单次时长上限",
            "crash": "程序异常退出",
            "environment": "执行器环境异常",
        }.get(why, "结果不完整")
        failure = why if status == "failed" else None
        if why == "completed" and result.get("exit") == 0:
            try:
                metrics = parse_output(folder)
                p = c.project()
                c.repo.verify_original(p.get("manifest"))
                files = c.get(t["pre"], "checkpoint")["manifest"]
                require(
                    all(digest_file(folder / "src" / f) == dg for f, dg in files.items()),
                    "运行输入发生变化",
                )
                status = "succeeded"
                failure = None
                note = "运行结束，指标已回读"
            except (KeyError, AttributeError, Problem, ValueError, TypeError, OSError):
                note = "输出、输入或数据契约校验失败"
                failure = "invalid_output"
        summary = log_tail(folder)
        r = c.get(t["round"], "round")
        goal_hit = status == "succeeded" and hit_target(r, metrics)
        cp = c.checkpoint(
            "finish",
            t["commit"],
            task=t["id"],
            variant=t["variant"],
            status=status,
            reason=note,
            metrics=metrics,
            output=t["path"] + "/stdout",
            exit=result.get("exit"),
        )
        saved = c.update(
            t,
            status=status,
            reason=note,
            failure=failure,
            exit=result.get("exit"),
            metrics=metrics,
            seconds=result.get("seconds", 0),
            peak_kib=result.get("peak_kib"),
            finished=now(),
            goal_hit=goal_hit,
            error_id=fingerprint([failure, summary]) if failure else None,
            post=cp["id"],
            log=summary,
        )
        seq = c.event(
            "experiment.finished",
            t["id"],
            status=status,
            commit=t["commit"],
            metrics=metrics,
            reason=note,
            seconds=saved["seconds"],
            peak_kib=saved.get("peak_kib"),
            checkpoint=cp["id"],
        )
        c.summarize(
            t["idea"],
            note + " " + serial(metrics),
            "failure" if failure else "experiment",
            seq,
            source=t["id"],
        )
        c.summarize(
            None,
            c.get(t["idea"], "idea")["name"] + " · " + note + " " + serial(metrics),
            "experiment",
            source=t["id"],
        )
        # 写入 Idea 回执并通知当前 T3 主会话。
        bindings = c.items("binding", idea=t["idea"], active=True)
        if bindings:
            from .reviews import wake

            if status != "cancelled":
                wake(c, t["idea"], seq, t["id"], "diagnose" if failure else "analyse")
            number = len(c.items("message", idea=t["idea"])) + 1
            message = c.create(
                "message",
                dict(
                    idea=t["idea"],
                    binding=bindings[0]["id"],
                    seq=number,
                    subject="实验回执",
                    text=scrub(note + " · " + serial(metrics)),
                    task=t["id"],
                    commit=t["commit"],
                    checkpoint=cp["id"],
                    status=status,
                    origin="system",
                    transport=bindings[0].get("mode", "manual"),
                ),
            )
            c.event(
                "session.message",
                message["id"],
                idea=t["idea"],
                number=number,
                task=t["id"],
                subject=message["subject"],
            )
        project = c.project()
        if project.get("reproduction_variant") == t["variant"]:
            paper = r.get("paper_metrics", {})
            differences = (
                {key: round(metrics[key] - paper[key], 10) for key in paper.keys() & metrics.keys()}
                if r.get("comparable")
                else {}
            )
            c.save_project(
                {
                    "reproduction": "completed" if status == "succeeded" else "blocked",
                    "replication_result": {
                        "task": t["id"],
                        "commit": t["commit"],
                        "measured": metrics,
                        "protocol": r["protocol"],
                        "paper": paper or "未登记可比数值",
                        "gap": r.get("protocol_gap", "可比性待核实"),
                        "difference_if_comparable": differences,
                        "unmatched": sorted(set(paper) - set(differences)),
                    },
                },
                project["revision"],
            )
        if goal_hit:
            for other in c.items("task", round=t["round"]):
                if other["status"] in ("queued", "waiting"):
                    self.cancel(c, other, "已达到量化停止条件")
            c.event("round.target_met", r["id"], task=t["id"], metrics=metrics)
        return saved

    def _reconcile(self, c, t):
        folder = job_dir(c, t)
        if (folder / "result.json").exists():
            result = read(folder / "result.json")
            if result.get("marker") == t.get("lease"):
                return self._finish(c, t, result)
        owner = read(folder / "owner.json") if (folder / "owner.json").exists() else None
        if owner and owner.get("marker") == t.get("lease") and owned(owner, t["lease"]):
            until = valid_until(c, t)
            if until <= time.time() or c.project()["stopped"] or t.get("cancel_requested"):
                (folder / "stop").touch(exist_ok=True)
                return t
            if t["status"] == "leased":
                try:
                    self.dispatch_check(
                        c, t, c.get(t["batch"], "batch") if t.get("batch") else None
                    )
                except (Problem, OSError, ValueError):
                    (folder / "stop").touch(exist_ok=True)
                    return t
                c.event(
                    "experiment.started",
                    t["id"],
                    commit=t["commit"],
                    device=t["device"],
                    command=t["command"],
                )
                t = c.update(t, status="running", reason="受控 CPU 执行中", started=now())
            if t["status"] == "running":
                go = folder / "go.json"
                if not go.exists() or abs(read(go)["until"] - until) > 0.5:
                    atomic(go, dict(marker=t["lease"], until=until))
            return t
        if t["status"] != "unknown" and time.time() - t["leased"] > 4:
            c.event("task.unknown", t["id"], reason="无法核实进程及回执")
            return c.update(t, status="unknown", reason="进程归属或退出结果不明，隔离等待核实")
        return t

    def sysctx(self, db, pid):
        return Context(self.store, db, pid, {"role": "system", "actor": "scheduler"}, uid("tick"))

    def tick(self):
        for tid, process in list(self.processes.items()):
            if process.poll() is not None:
                self.processes.pop(tid, None)
        with self.store.tx() as db:
            ids = [
                p[0]
                for p in db.execute(
                    "SELECT id FROM projects WHERE id IN (SELECT project FROM objects "
                    "WHERE (kind='task' AND json_extract(data,'$.status') IN ('queued','leased','running','unknown')) "
                    "OR (kind='batch' AND json_extract(data,'$.status') IN ('active','stopping'))) ORDER BY created"
                )
            ]
        launch = []
        active = 0
        for pid in ids:
            with self.store.tx(True) as db:
                c = self.sysctx(db, pid)
                for t in c.items("task"):
                    if t["status"] == "queued" and grant_until(c, t) <= time.time():
                        self.cancel(c, t, "执行者短期授权失效，未启动")
                        continue
                    if t["status"] in ACTIVE:
                        try:
                            self._reconcile(c, t)
                        except (ValueError, OSError, Problem, KeyError, TypeError):
                            if t["status"] != "unknown":
                                c.update(t, status="unknown", reason="执行记录异常，隔离待核实")
                self.review_batches(c)
                active += sum(1 for t in c.items("task") if t["status"] in ACTIVE)
        for pid in ids:
            with self.store.tx(True) as db:
                c = self.sysctx(db, pid)
                project = c.project()
                if project["paused"] or project["stopped"]:
                    continue
                if not c.items("task", status="queued"):
                    continue
                scope = effective(c)
                project_used = sum(1 for t in c.items("task") if t["status"] in ACTIVE)
                batches = c.items("batch", status="active")
                batch = batches[0] if batches else None
                for job in sorted(
                    c.items("task", status="queued"), key=lambda j: (-j["priority"], j["queued"])
                ):
                    reason = ""
                    if not batch and expires(c) <= time.time():
                        reason = "等待交互授权或指定批次"
                    elif active >= scope[0]["effective"]["cpu"]:
                        reason = "全局 CPU 槽位已满"
                    elif project_used >= effective(c, "task", job["id"])[-1]["effective"]["cpu"]:
                        reason = "项目或任务并行上限"
                    else:
                        try:
                            locked = self._lease(c, job, batch)
                            launch.append((pid, locked["id"]))
                            active += 1
                            project_used += 1
                        except Problem as ex:
                            reason = ex.message
                        except (ValueError, OSError):
                            reason = "输入或工作区核验失败"
                    if reason and reason != job.get("reason"):
                        c.update(job, reason=reason)
                        c.event("task.waiting", job["id"], reason=reason)
        for pid, tid in launch:
            self._start(pid, tid)
