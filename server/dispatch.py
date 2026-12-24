"""单一调度者与可恢复的 CPU 执行器。进程不以名称或未核对的 PID 为准。"""

import json
import os
import sys
import math
import secrets
import subprocess
import time

from .policies import effective
from . import autonomy, load_guard, gpu_live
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
    if task.get("autonomous"):
        return min(task.get("leased",time.time())+task["timeout"]+30,grant_until(c,task)) if autonomy.enabled(c) else 0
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
            with path.open("rb") as stream:
                result.append(scrub(stream.read(1048576).decode("utf8","replace"))[:limit])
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
        require(scope in ("all","pause_all", "project", "task", "pause", "resume"), "停止范围无效")
        if scope in ("all","pause_all"):
            stopped = []
            for row in c.db.execute("SELECT id,revision FROM projects").fetchall():
                other = Context(c.store, c.db, row["id"], c.auth, c.request)
                stopped.append(
                    self.run_stop(other, dict(scope="project" if scope=="all" else "pause", revision=row["revision"]))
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
        gpu=gpu_live.lease(self,c,t,c.get(t["round"],"round")) if t["device"]=="gpu" else None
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
            input_refs=t.get("input_refs",{}),
            output_files=t.get("output_files",[]),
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
        if os.name=="nt":
            job["windows"]=dict(root=str(c.store.root),reserve=c.store.reserve,
                                runtime=str(self.cpu_runtime) if not gpu else gpu["profile"]["runtime"])
        if t.get("input_refs"):
            job["input_refs"] = t["input_refs"]
            job["idea"] = t["idea"]
        output = None
        if t.get("evaluation_files"):
            output = self.allocate_task_output(c, t)
            job["output"] = str(c.store.root / output["path"])
            job["files"] = t["evaluation_files"]
        elif t.get("output_files") or gpu:
            (folder / "output").mkdir(mode=0o700)
            job["output"] = str(folder / "output")
            job["files"] = list(t.get("output_files",[]))
            if gpu:
                job["gpu"]=gpu
                job["files"]=list(dict.fromkeys([*job["files"],"best.pt","history.json"]))
        if t.get("autonomous") and t["device"]=="cpu":
            free=c.store.disk_status()["remaining"]
            job["host_cpu"]=dict(prefix=str(self.cpu_runtime) if self.cpu_runtime else None,
                                 file_bytes=min(10<<30,max(0,free-(4<<20))))
        atomic(folder / "job.json", job)
        leased = c.update(
            t,
            status="leased",
            reconstruction=output["id"] if output else None,
            gpu_job=gpu["id"] if gpu else None,
            cpu_runtime=(self.cpu_runtime.name if self.cpu_runtime else "system") if t["device"]=="cpu" else None,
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
                    [sys.executable if os.name=="nt" else "/usr/bin/python3", "-I", "-B", "-X","utf8", str(self.worker_file)],
                    env=({**os.environ,"RESEARCH_JOB":t["lease"]} if os.name=="nt" else
                        {"RESEARCH_JOB": t["lease"], "LANG": "C.UTF-8", "PATH": "/usr/bin:/bin"}),
                    cwd=folder,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=os.name!="nt",
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0,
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
        if t.get("gpu_job") and not gpu_live.progress(c,t,folder,result):
            return t
        why = result["reason"]
        status = "cancelled" if why in ("expired", "cancelled", "gpu_expired") else "failed"
        metrics = {}
        note = {
            "cancelled": "已按要求停止",
            "expired": "交互或批次授权已结束",
            "gpu_expired": "等待启动期间共享 GPU 额度已不足，未开始计算",
            "timeout": "达到单次时长上限",
            "crash": "程序异常退出",
            "environment": "执行器环境异常",
            "disk": "可用空间或单文件输出达到安全边界，已停止",
            "input_changed": "只读引用缺失、变更或无法校验，请重新登记并申请实验",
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
        if t.get("gpu_job"):
            gpu_live.checkpoint(self,c,saved,r,folder)
        # 写入 Idea 回执并通知当前 T3 主会话。
        bindings = c.items("binding", idea=t["idea"], active=True)
        if bindings:
            from .reviews import wake

            if status != "cancelled" and (not autonomy.enabled(c) or t.get("autonomous")):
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
        if t.get("autonomous"):
            why_blocked=autonomy.branch_state(c,r)
            if why_blocked:
                autonomy.notice(c,r["idea"],"branch."+r["branch"],why_blocked)
            if goal_hit:
                autonomy.notice(c,r["idea"],"target."+r["branch"],"已达停止条件",metrics=metrics)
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
        if t.get("gpu_job") and t["status"]!="unknown":
            gpu_live.progress(c,t,folder)
        owner = read(folder / "owner.json") if (folder / "owner.json").exists() else None
        if owner and owner.get("marker") == t.get("lease") and owned(owner, t["lease"]):
            until = valid_until(c, t)
            if until <= time.time() or c.project()["stopped"] or t.get("cancel_requested") or (t.get("gpu_job") and c.project()["paused"]):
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
                t = c.update(t, status="running", reason="受控 "+t["device"].upper()+" 执行中", started=now())
            if t["status"] == "running":
                go = folder / "go.json"
                hold=""
                if t.get("autonomous") and not t.get("gpu_job"):
                    hold="研究者暂停" if c.project()["paused"] else load_guard.limit(self.load,running=True)
                    if not hold and t.get("throttled") and time.time()-t.get("pressure_at",0)<5:
                        hold="等待负载稳定"
                    if hold!=t.get("throttled",""):
                        t=c.update(t,throttled=hold,reason=hold or "受控 CPU 执行中",
                            pressure_at=time.time() if hold and hold!="等待负载稳定" else t.get("pressure_at",0))
                if not go.exists() or abs(read(go)["until"] - until)>0.5 or bool(hold)!=read(go).get("pause",False):
                    atomic(go,dict(marker=t["lease"],until=until,pause=bool(hold)))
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
        active = 0
        dynamic = bool(self.store.autonomous)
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
                for t in c.items("task"):
                    if t["device"]=="cpu" and t["status"] in ACTIVE:
                        active+=1
        launch=[]
        with self.store.tx(True) as db:
            chosen=gpu_live.select(self,db) if ids else None
        for pid in ids:
            with self.store.tx(True) as db:
                c = self.sysctx(db, pid)
                project = c.project()
                if project["paused"] or project["stopped"]:
                    continue
                if getattr(self,"closing",False):
                    continue
                if not c.items("task", status="queued"):
                    continue
                scope = None if dynamic else effective(c)
                project_used = sum(1 for t in c.items("task") if t["device"]=="cpu" and t["status"] in ACTIVE)
                batches = c.items("batch", status="active")
                batch = batches[0] if batches else None
                for job in sorted(
                    c.items("task", status="queued"), key=lambda j: (-j["priority"], j["queued"])
                ):
                    reason = ""
                    if job.get("legacy_hold"):
                        continue
                    if job["device"]=="gpu" and job["id"]!=chosen:
                        reason="等待显存、共享名额、独占顺序或 GPU 余额"
                    elif job.get("autonomous"):
                        if not autonomy.enabled(c):
                            reason="自主调度已关闭"
                        elif batch:
                            reason="等待旧批次结束"
                        else:
                            plan=c.get(job["round"],"round")
                            reason=autonomy.branch_state(c,plan)
                            if c.items("validation",idea=job["idea"],category="branch_stop",branch=plan["branch"]):
                                reason="已结束此技术分支"

                    if reason:
                        pass
                    elif not job.get("autonomous") and not batch and expires(c) <= time.time():
                        reason = "等待交互授权或指定批次"
                    elif dynamic and (pressure:=load_guard.limit(self.load)):
                        reason=pressure
                    elif not dynamic and job["device"]=="cpu" and active >= scope[0]["effective"]["cpu"]:
                        reason = "全局 CPU 槽位已满"
                    elif not dynamic and job["device"]=="cpu" and project_used >= effective(c, "task", job["id"])[-1]["effective"]["cpu"]:
                        reason = "项目或任务并行上限"
                    else:
                        try:
                            db.execute("SAVEPOINT attempt_lease")
                            try:
                                locked = self._lease(c, job, batch)
                            except Exception:
                                db.execute("ROLLBACK TO attempt_lease")
                                raise
                            finally:
                                db.execute("RELEASE attempt_lease")
                            launch.append((pid, locked["id"]))
                            if job["device"]=="cpu":
                                active += 1
                                project_used += 1
                        except Problem as ex:
                            reason = ex.message
                        except (ValueError, OSError):
                            reason = "输入或工作区核验失败"
                    if reason and job.get("autonomous") and time.time()-job["queued"]>=60:
                        autonomy.notice(c,job["idea"],"wait."+job["variant"],reason)
                    if reason and reason != job.get("reason"):
                        c.update(job, reason=reason)
                        c.event("task.waiting", job["id"], reason=reason)
        for pid, tid in launch:
            self._start(pid, tid)
