"""唯一业务入口。网络通道完成认证，命令体不接受身份或授权声明。"""

import json
import os
import re
import threading
import time
from pathlib import Path

from . import __version__, kb, pool, autonomy, gpu_live
from .dispatch import Dispatch, expires
from .gitstore import ident
from .ideas import Ideas, field
from .library import Library
from .meter import Meter, account
from .reconstruction import Reconstructions, local_paths
from .reviews import Reviews, REVIEW_ONLY
from .policies import Policies
from .reports import Reports
from .rounds import Rounds
from .rules import Problem, fingerprint, require, serial, summarize
from .storage import Context, now, secure_hash, uid
from .works import Works

READ = {
    "reconstruction.files",
    "project.digest",
    "probe.status",
    "probe.estimate",
    "project.origin",
    "inherited",
    "import.preview",
    "team.summary",
    "project.summary",
    "policy.get",
    "policy.preview",
    "variant.diff",
    "asset.check",
    "context.get",
    "trace.search",
    "log.get",
    "handoff",
    "knowledge.search",
    "knowledge.read",
    "reference.read",
    "report.get",
    "batch.preview",
    "session.mail",
    "round.list",
    "task.status",
}
WRITE = {
    "direction.request",
    "validation.record",
    "reconstruction.prepare",
    "reconstruction.review",
    "review.request",
    "idea.request_activation",
    "manager.propose",
    "probe.demo",
    "probe.extend",
    "probe.request",
    "session.unlink",
    "demo.prepare",
    "project.create",
    "reproduction.set",
    "idea.propose",
    "idea.extend",
    "idea.inherit",
    "variant.create",
    "variant.save",
    "variant.promote",
    "question.ask",
    "decision.apply",
    "memory.add",
    "policy.patch",
    "control.start",
    "control.beat",
    "control.end",
    "session.bind",
    "session.post",
    "grant.issue",
    "grant.revoke",
    "run.spawn",
    "round.propose",
    "round.revoke",
    "experiment.enqueue",
    "task.dispatch",
    "run.stop",
    "work.plan",
    "work.integrate",
    "asset.register",
    "asset.status",
    "batch.start",
    "batch.revoke",
    "report.save",
    "reference.add",
    "run.report",
}
VERSIONED = {
    "direction.request",
    "reconstruction.review",
    "idea.request_activation",
    "reproduction.set",
    "idea.extend",
    "idea.inherit",
    "variant.create",
    "variant.save",
    "variant.promote",
    "decision.apply",
    "policy.patch",
    "session.bind",
    "round.propose",
    "round.revoke",
    "experiment.enqueue",
    "task.dispatch",
    "work.integrate",
    "asset.status",
    "batch.revoke",
}
SIDE_EFFECTS = {
    "reconstruction.prepare",
    "demo.prepare",
    "project.create",
    "reproduction.set",
    "variant.create",
    "variant.save",
    "decision.apply",
    "work.integrate",
    "report.save",
}
PRE_PROJECT = {"demo.prepare", "project.create", "import.preview", "team.summary"}


def authenticate_agent(store, key, thread):
    with store.tx() as db:
        rec = db.execute(
            "SELECT * FROM authorities WHERE digest=? AND expires>? AND dead=0",
            (secure_hash(key), time.time()),
        ).fetchone()
        require(rec, "凭据过期、已撤销或无效", "AUTH_REQUIRED")
        scope = json.loads(rec["scope"])
        if scope["thread"]:
            require(scope["thread"] == thread, "会话与授权不匹配", "SCOPE_DENIED")
        return {**scope, "actor": rec["actor"], "project": rec["project"], "until": rec["expires"]}


def public_row(row):
    return {k: v for k, v in row.items() if k not in ("lease", "marker", "password", "access_once", "cohort", "windows_stamps")}


def actor_check(c, action, a):
    user = c.auth
    if user["role"] == "human":
        return
    require(
        user["project"] == c.pid and action in user["actions"], "项目或动作未获授权", "SCOPE_DENIED"
    )
    if user.get("transport") == "t3-mcp":
        bound = c.get(user["binding"], "binding")
        require(
            bound["active"]
            and bound["mode"] == "t3"
            and bound["thread"] == user["thread"]
            and bound.get("session_key") == user["session_key"]
            and user["role"] == bound["role"]
            and user.get("idea") == bound.get("idea"),
            "会话关联已失效",
            "SCOPE_DENIED",
        )
        require(not c.project()["stopped"] or action in READ, "项目已停止", "STOPPED")
    else:
        require(
            user.get("until", 0) > time.time()
            and c.one(
                "SELECT 1 FROM authorities WHERE actor=? AND project=? AND dead=0 AND expires>?",
                (user["actor"], c.pid, time.time()),
            ),
            "授权已过期",
            "AUTH_REQUIRED",
        )
    idea = user.get("idea")
    if not idea and action == "idea.propose":
        require(not a.get("parents"), "新想法入口不能指定既有来源", "SCOPE_DENIED")
    if idea:
        if action in ("probe.status", "probe.extend", "manager.propose"):
            require(a.get("idea") == idea, "目标超出授权", "SCOPE_DENIED")
        require(not a.get("idea") or a["idea"] == idea, "目标想法与授权不匹配", "SCOPE_DENIED")
        if action in (
            "variant.create",
            "probe.extend",
            "probe.status",
            "memory.add",
            "context.get",
            "inherited",
            "question.ask",
            "session.post",
            "session.mail",
            "handoff",
        ):
            require(a.get("idea") == idea, "需要指定获准 Idea", "SCOPE_DENIED")
        if action == "idea.propose":
            require(
                not a.get("parents") or all(x["idea"] == idea for x in a["parents"]),
                "其他来源需单独授权",
                "SCOPE_DENIED",
            )
        if action == "trace.search":
            require(a.get("target"), "请指定授权对象", "SCOPE_DENIED")
            target = c.get(a["target"])
            require(
                target["id"] == idea or target.get("idea") == idea,
                "轨迹对象非当前想法",
                "SCOPE_DENIED",
            )
        for k in ("id", "task", "variant", "round", "retry_of"):
            if a.get(k):
                obj = c.get(a[k])
                require(
                    obj["id"] == idea or obj.get("idea") == idea, "对象不在授权范围", "SCOPE_DENIED"
                )
                if obj["kind"] == "variant" and user.get("variant"):
                    require(obj["id"] == user["variant"], "工作区不在授权范围", "SCOPE_DENIED")
                if obj["kind"] in ("round", "task") and user.get("variant"):
                    require(
                        obj["variant"] == user["variant"],
                        "任务或轮次不属于授权方案",
                        "SCOPE_DENIED",
                    )
                if obj["kind"] == "task" and user.get("task"):
                    require(obj["id"] == user["task"], "该任务未授权", "SCOPE_DENIED")
    if action in ("variant.save", "variant.diff", "variant.promote") and user.get("variant"):
        require(a["id"] == user["variant"], "不能写入其他方案", "SCOPE_DENIED")
    if user.get("task") and action == "variant.save":
        require(a.get("task") == user["task"], "需要任务绑定")
    if action == "variant.save":
        require("changes" in a and not a.get("fixture_module"), "仅可提交明确文件变更")
    if action == "context.get" and user.get("variant"):
        require(a.get("variant") == user["variant"], "请指定获准方案")
    if action == "memory.add" and user["role"] == "review":
        require(a.get("category") == "review", "评审仅可追加意见", "SCOPE_DENIED")


class Hub(autonomy.Validation, Reconstructions, Reviews, Meter, Ideas, Policies, Rounds, Dispatch, Reports, Library, Works):
    role_actions = {
        "agent": [
            "variant.create",
            "probe.status",
            "probe.estimate",
            "probe.request",
            "probe.extend",
            "memory.add",
            "idea.propose",
            "context.get",
            "inherited",
            "question.ask",
            "variant.diff",
            "variant.save",
            "variant.promote",
            "session.post",
            "session.mail",
            "project.summary",
            "handoff",
            "task.status",
            "trace.search",
            "log.get",
            "round.propose",
            "round.list",
            "experiment.enqueue",
        ],
        "manager": [
            "project.digest",
            "manager.propose",
            "project.summary",
            "context.get",
            "inherited",
            "handoff",
            "question.ask",
            "session.mail",
            "session.post",
        ],
        "memory": ["memory.add", "trace.search", "context.get"],
        "review": ["context.get", "variant.diff", "log.get", "memory.add", "task.status"],
    }

    def __init__(self, store, resources, isolated=False, *, autonomous=False):
        store.autonomous = autonomous
        self.load = None
        self.store = store
        self.resources = Path(resources)
        self.worker_file = self.resources / ("server/win_worker.py" if os.name=="nt" else "server/worker.py")
        self.models = {}
        self.agent_adapter = None
        self.gpu_enforced = False  # legacy probe adapter stays disabled
        self.gpu_profile=None
        self.gpu_sharing = gpu_live.SHARING.copy()
        self.gpu_reason="GPU 运行环境尚未通过验收"
        self.probe_adapter = None
        self.t3 = None
        self.phone = None
        self.require_t3 = False
        self.cpu_isolated = isolated
        self.cpu_runtime = None
        self.processes = {}
        self.knowledge = kb
        self.health = {
            "cpu": isolated,
            "gpu": None,
            "desktop": "manual",
            "global_quota": False,
            "knowledge": {"ready": False, "state": "未检查"},
            "updated": None,
        }
        self.service_warning = ""
        self.turn_lock = threading.Lock()

    def demo_prepare(self, c, a):
        from .demo import prepare

        return prepare(self, c, a)

    def team_summary(self, c, a):
        c.require_human()
        return {
            "projects": [
                self.project_summary(Context(c.store, c.db, r[0], c.auth, c.request), {})
                for r in c.db.execute("SELECT id FROM projects ORDER BY created DESC")
            ]
        }

    def session_post(self, c, a):
        idea = c.get(a["idea"], "idea")
        subject = field(a, "subject", 160)
        message = field(a, "text", 8000)
        binding = c.items("binding", idea=idea["id"], active=True)
        require(binding, "请先完成手动会话关联", "CAPABILITY_MISSING")
        if c.auth["role"] != "human":
            require(
                c.auth.get("thread") == binding[0]["thread"], "无权向此会话发消息", "SCOPE_DENIED"
            )
        num = len(c.items("message", idea=idea["id"])) + 1
        msg = c.create(
            "message",
            dict(
                idea=idea["id"],
                binding=binding[0]["id"],
                subject=subject,
                text=message,
                seq=num,
                origin=c.auth["role"],
                transport="manual",
            ),
        )
        c.event("session.message", msg["id"], idea=idea["id"], number=num, subject=subject)
        return msg

    def session_mail(self, c, a):
        o = c.get(a["idea"], "idea")
        bindings = c.items("binding", idea=o["id"], active=True)
        require(bindings, "没有当前关联", "NOT_FOUND")
        if c.auth["role"] != "human":
            require(c.auth.get("thread") == bindings[0]["thread"], "授权会话不匹配", "SCOPE_DENIED")
        rows = [
            x
            for x in c.items("message", idea=o["id"], binding=bindings[0]["id"])
            if x["seq"] > a.get("after", 0)
        ]
        return {
            "items": rows[:15],
            "remaining": max(0, len(rows) - 15),
            "binding": bindings[0]["id"],
            "decisions": [
                {
                    k: d.get(k)
                    for k in ("id", "title", "type", "status", "revision", "note", "decided")
                }
                for d in c.items("decision", idea=o["id"])[-10:]
            ],
        }

    def task_status(self, c, a):
        return public_row(c.get(a["task"], "task"))

    def task_dispatch(self, c, a):
        return self.experiment_enqueue(c, a)

    def run_report(self, c, a):
        raise Problem("SCOPE_DENIED", "执行器回执仅由已登记的监护进程提交")

    def command(self, auth, request):
        require(
            isinstance(request, dict)
            and set(request) <= {"action", "project", "args", "request_id"},
            "请求含未知或伪造的身份字段",
            "SCOPE_DENIED",
        )
        action = request["action"]
        a = request.get("args", {})
        rid = request.get("request_id", "")
        project = request.get("project") or None
        require(action in READ | WRITE, "命令不存在", "NOT_FOUND")
        if self.require_t3 and (
            action in REVIEW_ONLY
            or (action == "idea.extend" and isinstance(a, dict) and a.get("status") == "active")
        ):
            require(
                (
                    auth.get("channel") == "t3-browser"
                    or (
                        action == "decision.apply"
                        and auth.get("channel") == "t3-desktop"
                        and getattr(self.t3, "desktop", None)
                        and auth["actor"].startswith("t3desktop_")
                        and auth.get("review_run")
                    )
                    or (
                        action == "decision.apply"
                        and auth.get("channel") == "t3-android"
                        and self.phone
                        and self.phone.enabled
                    )
                )
                and auth["role"] == "human",
                "请在已配对的 T3 桌面端、网页或 Android 端确认",
                "NEEDS_APPROVAL",
            )
        if (
            self.t3
            and self.t3.provider
            and self.t3.provider.get("echo")
            and action
            in (
                "project.create",
                "import.preview",
                "knowledge.search",
                "knowledge.read",
                "reference.add",
            )
        ):
            require(
                action == "import.preview" and a.get("source") == "@fixture",
                "独立演练不导入真实研究数据，不连接知识库。",
                "SCOPE_DENIED",
            )
        require(
            isinstance(a, dict) and not set(a).intersection({"actor", "authorized", "is_admin"}),
            "参数含身份声明",
            "SCOPE_DENIED",
        )
        if action not in PRE_PROJECT:
            ident(project)
        else:
            require(project is None, "不应指定已有项目")
        if action in VERSIONED:
            require(type(a.get("revision")) is int, "缺少预期修订号", "STALE_REVISION")
        if action == "run.stop" and a.get("scope") not in ("all","pause_all"):
            require(type(a.get("revision")) is int, "停止需核对修订号", "STALE_REVISION")
        method = getattr(self, action.replace(".", "_"))
        if action in READ:
            with self.store.tx() as db:
                c = Context(self.store, db, project, auth, rid or uid("read"))
                actor_check(c, action, a)
                if project:
                    c.project()
                return method(c, a)
        require(
            isinstance(rid, str) and re.fullmatch("[A-Za-z0-9_.-]{8,120}", rid), "需要唯一请求 ID"
        )
        digest = fingerprint(request)
        with self.store.writer:
            with self.store.tx(True) as db:
                c = Context(self.store, db, project, auth, rid)
                actor_check(c, action, a)
                if project:
                    c.project()
                old = c.one("SELECT * FROM receipts WHERE request=?", (rid,))
                if old:
                    require(
                        old["actor"] == auth["actor"] and old["digest"] == digest,
                        "请求编号已用于其他内容",
                        "CONFLICT",
                    )
                    return json.loads(old["result"])
                if action in ("demo.prepare", "project.create"):
                    project = uid("project")
                if action in SIDE_EFFECTS:
                    op = c.one("SELECT * FROM operations WHERE request=?", (rid,))
                    if op:
                        require(
                            op["digest"] == digest and op["actor"] == auth["actor"],
                            "请求编号冲突",
                            "CONFLICT",
                        )
                        require(
                            op["state"] == "rejected",
                            "存在未核实的文件操作，不重复执行",
                            "OUTCOME_UNKNOWN",
                        )
                    db.execute(
                        "INSERT OR REPLACE INTO operations VALUES(?,?,?,?,?,?,?,?)",
                        (rid, auth["actor"], project, action, digest, "pending", now(), now()),
                    )
            try:
                with self.store.tx(True) as db:
                    c = Context(self.store, db, project, auth, rid)
                    actor_check(c, action, a)
                    result = method(c, a)
                    if action in SIDE_EFFECTS:
                        db.execute(
                            "UPDATE operations SET state='done',updated=? WHERE request=?",
                            (now(), rid),
                        )
                    if action != "control.beat":
                        c.event("command.accepted", c.pid, action=action)
                    safe = public_row(result)
                    if "access_once" in result:
                        safe["notice"] = "一次性凭据不重复展示"
                    db.execute(
                        "INSERT INTO receipts VALUES(?,?,?,?,?,?)",
                        (rid, auth["actor"], digest, project, serial(safe), now()),
                    )
                    return result
            except Problem as exc:
                if project and getattr(self.store,"autonomous",False) and exc.code=="SCOPE_DENIED":
                    with self.store.tx(True) as db:
                        if db.execute("SELECT 1 FROM projects WHERE id=?",(project,)).fetchone():
                            Context(self.store,db,project,auth,rid).event("security.denied",project,action=action)
                if action in SIDE_EFFECTS and exc.code not in (
                    "GIT_ERROR",
                    "OUTCOME_UNKNOWN",
                    "INTEGRITY_ERROR",
                    "SOURCE_MISMATCH",
                ):
                    with self.store.tx(True) as db:
                        db.execute(
                            "UPDATE operations SET state='rejected',updated=? WHERE request=?",
                            (now(), rid),
                        )
                raise

    def snapshot(self, auth, project=None):
        require(auth["role"] == "human", "快照仅限本地研究者", "SCOPE_DENIED")
        with self.store.tx() as db:
            projects = []
            seq = db.execute("SELECT coalesce(max(seq),0) FROM events").fetchone()[0]
            for row in db.execute("SELECT * FROM projects ORDER BY created DESC"):
                c = Context(self.store, db, row["id"], auth, "read")
                item = self.project_summary(c, {})
                projects.append(
                    {
                        **item,
                        "created": row["created"],
                        "revision": row["revision"],
                        "fixture": json.loads(row["data"])["fixture"],
                    }
                )
            pid = project or (projects[0]["id"] if projects else None)
            disk=None
            if getattr(self.store,"autonomous",False):
                try:
                    disk=self.store.disk_status()
                except (Problem,OSError):
                    disk={"unavailable":True}
            status = {
                "projects": projects,
                "cursor": seq,
                "resources": pool.counts(db),
                "health": {**self.health,"gpu_enforced":bool(self.gpu_profile)},
                "notice": self.service_warning,
                "project": None,
                "now": time.time(),
                "actions": self.role_actions,
                "version": __version__,
                "platform": "windows" if os.name=="nt" else "linux",
                "autonomous": getattr(self.store,"autonomous",False),
                "validation_policy": dict(cpu_runtime=self.cpu_runtime.name if self.cpu_runtime else "system",
                    cpu_concurrency="load" if getattr(self.store,"autonomous",False) else "slots",cpu=80,memory=80,timeout=7200,gpu_hours=8,disk_gb=100,
                    api_unlimited=True,daily_cost_limit=None,stage_cost_limit=None,
                    gpu_live=bool(self.gpu_profile),gpu_missing=[] if self.gpu_profile else [self.gpu_reason],
                    gpu_name=self.gpu_profile["name"] if self.gpu_profile else None,
                    gpu_sharing=self.gpu_sharing if self.gpu_profile else None,
                    disk=disk,load=self.load),
                "mobile": self.phone.public() if self.phone else {"available": False},
                "t3": {
                    **(self.t3.status() if self.t3 else {"online": False, "reason": "T3 未连接"}),
                    "required": self.require_t3,
                    "url": self.t3.url if self.t3 else "",
                },
            }
            if not pid:
                return status
            c = Context(self.store, db, pid, auth, "snapshot")
            p = c.project()
            p.pop("manifest", None)
            if not p["fixture"] and getattr(self.t3, "desktop", None):
                status["t3"]["desktop"] = self.t3.desktop.status(pid)
            status.update(
                project=p,
                local_references=[
                    dict(id=r["id"],idea=r["idea"],mode=r["manifest"]["mode"],
                         label=r["label"],version=r["version"],bytes=r["bytes"])
                    for r in c.items("local_import",status="ready")
                    if r["idea"] and r["manifest"].get("mode") in ("dataset","weights")
                ],
                edges=c.edges(),
                policy=self.policy_get(c, {}),
                control_until=expires(c),
                my_control=c.one(
                    "SELECT coalesce(max(expires),0) FROM controllers WHERE project=? AND controller=?",
                    (pid, c.actor),
                )[0],
                events=[
                    c.unpack(v)
                    for v in db.execute(
                        "SELECT * FROM events WHERE project=? AND topic!=? ORDER BY seq DESC LIMIT 18",
                        (pid, "command.accepted"),
                    )
                ],
                unresolved=[
                    dict(r)
                    for r in db.execute(
                        "SELECT request,action,created FROM operations WHERE project=? AND state='pending'",
                        (pid,),
                    )
                ],
                grants=[
                    dict(r)
                    for r in db.execute(
                        "SELECT actor,expires,dead,scope FROM authorities WHERE project=? ORDER BY expires DESC LIMIT 30",
                        (pid,),
                    )
                ],
            )
            for k in (
                "validation","allocation","notice","gpu_job",
                "reconstruction",
                "delivery",
                "probe",
                "wake",
                "credit",
                "idea",
                "variant",
                "decision",
                "round",
                "task",
                "work",
                "asset",
                "binding",
                "message",
                "memory",
                "reference",
                "batch",
                "report",
                "run",
                "checkpoint",
            ):
                rows = []
                for row in c.items(k):
                    item = public_row(row)
                    if k == "decision" and item["type"] == "local_import":
                        imp = c.get(item["subject"], "local_import")
                        item["import_info"] = {
                            "status": imp["status"] if item["status"] == "approved" else item["status"],
                            "reason": imp.get("reason", ""),
                            "path": imp.get("path", "") if imp["status"] == "ready" else "",
                            "files": imp["manifest"]["files"] if item["status"] == "pending" else [],
                        }
                    if k == "reconstruction":
                        item["local"] = local_paths(self.store, self.resources, pid, item["id"])
                    if k == "binding":
                        item.pop("session_key", None)
                    if k == "report":
                        item.pop("facts", None)
                    if k == "checkpoint":
                        item.pop("manifest", None)
                    if k == "task":
                        item.pop("log", None)
                    if k == "work":
                        item["plan"].pop("expected", None)
                    rows.append(item)
                status["notifications" if k=="notice" else k] = rows if k not in ("message", "memory", "checkpoint") else rows[-100:]
            for i in status["idea"]:
                i["cpu_seconds"]=sum(t.get("seconds",0) for t in status["task"] if t["idea"]==i["id"] and t["device"]=="cpu")
                i["meter"] = account(c, i["id"])
                if p["fixture"]:
                    i["sim_meter"] = account(c, i["id"], True)
                i["execution"] = summarize(
                    [t for t in status["task"] if t["idea"] == i["id"]],
                    [d for d in status["decision"] if d["idea"] == i["id"]],
                )
            return status
