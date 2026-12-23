"""T3 研究审批。仅接受已核验的网页、桌面或 Android 会话。"""

import re
import time

from .ideas import field
from .meter import HOUR, account
from .rules import require, serial
from .storage import now

ROUND_TYPES = ("round", "next_round", "high_gpu", "scope")
REVIEW_ONLY = {
    "session.bind",
    "grant.issue",
    "decision.apply",
    "batch.start",
    "control.start",
    "policy.patch",
    "run.spawn",
}
ALLOWED_CHANGES = {"guidance", "acceptance", "direction", "paragraphs", "constraints"}
LABELS = {
    "continuation":"有限续训",
    "direction":"研究方向",
    "local_import": "本地文件导入",
    "reconstruction": "重建验收",
    "idea": "新 Idea",
    "inherit": "来源继承",
    "round": "实验审批",
    "next_round": "下一轮",
    "high_gpu": "GPU 预算",
    "scope": "变更范围",
    "question": "研究问题",
    "credit": "测算追加",
    "probe_limit": "测算限额",
    "manager": "总管干预",
    "link": "会话关联",
    "batch": "无人值守批次",
    "control": "交互运行",
    "policy": "资源策略",
    "activation": "恢复 Idea",
    "notify": "主会话唤起",
}


def delivery(c, d, generation=1, reason=None, kind="delivery"):
    job = c.create(
        kind,
        dict(
            decision=d["id"],
            generation=generation,
            status="queued",
            idea=d["idea"],
            revision_at_open=d["revision"],
            signature=d["signature"],
            tries=0,
            retry_after=0,
            reason=reason,
        ),
    )
    c.event("t3.queued", job["id"], decision=d["id"], generation=generation)
    return job


def wake(c, idea, event, target, purpose):
    current = c.items("binding", active=True, idea=idea)
    if not current or current[0]["mode"] != "t3":
        return
    binding = current[0]
    if getattr(c.store,"autonomous",False) and purpose not in ("diagnose","analyse","decision"):
        return
    if c.items("wake",binding=binding["id"],event=event,purpose=purpose):
        return
    job = c.create(
        "wake",
        dict(
            idea=idea,
            binding=binding["id"],
            status="queued",
            autonomous=getattr(c.store,"autonomous",False),
            source=target,
            purpose=purpose,
            event=event,
            retry_after=0,
            tries=0,
        ),
    )
    c.event("t3.wake.queued", job["id"], event=event, idea=idea)


class Reviews:
    def idea_request_activation(self, c, a):
        require(
            c.auth.get("transport") == "t3-mcp"
            and c.auth["role"] == "agent"
            and c.auth["idea"] == a.get("idea")
            and set(a) == {"idea", "revision"},
            "主会话只能申请激活自己的草稿",
            "SCOPE_DENIED",
        )
        i = c.get(a["idea"], "idea", a["revision"])
        require(i["status"] == "draft", "仅草稿可在主会话中申请激活")
        return self._activation_request(c, i)

    def _activation_request(self, c, i):
        require(i["status"] not in ("pending", "active"), "无法恢复此想法")
        for d in c.items("decision", status="pending", type="activation", idea=i["id"]):
            if d["subject_rev"] == i["revision"] and d["expires"] > time.time():
                return d
        return self._decision(
            c, "activation", i["id"],
            ("激活草稿 · " if i["status"] == "draft" else "恢复想法 · ") + i["name"],
            dict(status=i["status"], goal=i["goal"]), i["id"], i["revision"],
        )

    def manager_propose(self, c, a):
        require(c.auth["role"] in ("manager", "human"), "仅项目总管可发起干预", "SCOPE_DENIED")
        i = c.get(a["idea"], "idea", a["revision"])
        change = a["changes"]
        require(
            isinstance(change, dict) and change and set(change) <= ALLOWED_CHANGES,
            "总管仅可申请指定方向、约束、原文补充或验收标准",
            "SCOPE_DENIED",
        )
        for k, v in change.items():
            if k == "paragraphs":
                from .ideas import fragments

                fragments(change)
            else:
                field(change, k, 100 if k == "direction" else 4000, k != "direction")
        require(len(serial(change)) <= 4000, "请分批提出明确的修改")
        return self._decision(
            c,
            "manager",
            i["id"],
            "总管申请修改 · " + i["name"],
            {
                "changes": change,
                "why": field(a, "why", 600),
                "before": {k: i[k] for k in change if k != "paragraphs"},
            },
            i["id"],
            i["revision"],
        )

    def project_digest(self, c, a):
        require(c.auth["role"] in ("manager", "human"), "仅项目总管或研究者可查看", "SCOPE_DENIED")
        return {
            **self.project_summary(c, a),
            "ideas": [
                dict(
                    id=i["id"],
                    name=i["name"],
                    goal=i["goal"],
                    revision=i["revision"],
                    status=i["status"],
                    conclusion=i["conclusion"],
                    budget=account(c, i["id"]),
                    recent=c.items("memory", idea=i["id"])[-3:],
                    pending=[
                        d["title"] for d in c.items("decision", idea=i["id"], status="pending")
                    ],
                )
                for i in c.items("idea")
            ],
            "history": c.items("memory", idea=None)[-20:],
        }

    def review_request(self, c, a):
        c.require_human()
        kind = a["kind"]
        params = a.get("params", {})
        require(isinstance(params, dict), "参数格式无效")
        p = c.project()
        if getattr(c.store,"autonomous",False) and kind in ("control","notify","batch"):
            return dict(status="automatic",message="按当前绑定、暂停状态与资源限制自动调度")
        if kind == "probe_limit":
            return self.request_probe_limit(c, params)
        if kind == "notify":
            require(
                self.t3 and not self.t3.provider, "当前环境不需要额外开通", "CAPABILITY_MISSING"
            )
            require(
                c.one(
                    "SELECT 1 FROM controllers WHERE project=? AND controller=? AND expires>?",
                    (c.pid, c.actor, time.time()),
                ),
                "请先申请交互运行",
                "NEEDS_APPROVAL",
            )
            b = c.get(params["id"], "binding", params["revision"])
            require(
                b["active"] and b["mode"] == "t3" and b.get("role") == "agent", "请先核实 T3 主会话"
            )
            from .meter import number
            from .t3_bridge import Offline
            from .rules import Problem

            try:
                thread = self.t3.cli("thread", "show", b["thread"])["thread"]
            except Offline as exc:
                raise Problem("NOT_FOUND", "找不到对应主会话") from exc
            require(
                thread["threadId"] == b["thread"]
                and not thread["archived"]
                and not thread.get("parentThreadId")
                and thread["runtimeMode"] == "approval-required",
                "请先在 T3 主会话切换到 Supervised 模式",
                "SCOPE_DENIED",
            )
            turns = number(params["turns"], "最多唤起次数", 1, 30, True)
            minutes = number(params["minutes"], "分钟数", 1, 60, True)
            spec = dict(
                controller=c.actor,
                thread=b["thread"],
                instance=thread["providerInstanceId"],
                model=thread["model"],
                turns=turns,
                minutes=minutes,
            )
            return self._decision(
                c,
                kind,
                b["id"],
                "授权交互期间唤起主会话",
                spec,
                b["idea"],
                b["revision"],
                seconds=300,
            )
        if kind == "batch":
            scope = self.batch_preview(c, params)
            require(scope["signature"] == params["signature"], "批次已改变", "STALE_REVISION")
            return self._decision(
                c, kind, p["id"], "确认限定批次", scope, seconds=scope["expires"] - time.time()
            )
        if kind == "control":
            require(not p["stopped"], "项目已停止")
            return self._decision(
                c,
                kind,
                p["id"],
                "开启本机交互执行",
                dict(
                    controller=c.actor,
                    text="允许此项目已审批 CPU 作业在此看板持续在线时派发，离线后按交互宽限期停止。",
                ),
                revision=p["revision"],
                seconds=300,
            )
        if kind == "policy":
            preview = self.policy_preview(c, params)
            require(preview["signature"] == params["signature"], "策略预览已变化", "STALE_REVISION")
            return self._decision(
                c, kind, p["id"], "调整资源策略", dict(params=params, preview=preview)
            )
        if kind == "activation":
            i = c.get(params["id"], "idea", params["revision"])
            return self._activation_request(c, i)
        if kind == "link":
            thread = field(params, "thread", 160)
            require(self.t3, "T3 网页未连接", "CAPABILITY_MISSING")
            require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_:-]{5,159}", thread), "会话编号无效")
            from .t3_bridge import Offline

            try:
                target = self.t3.cli("thread", "show", thread)["thread"]
            except Offline as exc:
                from .rules import Problem

                raise Problem("NOT_FOUND", "无法确认 T3 会话，请检查编号") from exc
            require(
                target["threadId"] == thread
                and not target["archived"]
                and not target.get("parentThreadId"),
                "只能关联可用的 T3 主会话",
            )
            return self.link_request(
                c,
                dict(
                    thread=thread,
                    idea=params.get("idea"),
                    role=params.get("role", "agent"),
                    label=target.get("title", "")[:100],
                    session_key=self.t3.thread_key(thread),
                ),
            )
        require(False, "未知审批类型")

    def link_request(self, c, a):
        require(
            c.auth["role"] == "human" or c.auth.get("transport") == "t3-mcp",
            "只能从本人看板或 T3 会话申请",
            "SCOPE_DENIED",
        )
        thread = field(a, "thread", 160)
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_:-]{5,159}", thread), "T3 会话 ID 格式无效")
        role = a.get("role", "agent")
        require(role in ("manager", "agent"), "角色无效")
        idea = c.get(a["idea"], "idea") if role == "agent" else None
        target = idea["id"] if idea else None
        current = c.items("binding", idea=target, active=True)
        old = current[0] if current else None
        scope = dict(
            thread=thread,
            role=role,
            replace=old["id"] if old else None,
            old_thread=old["thread"] if old else None,
            session_key=a.get("session_key"),
            label=field(a, "label", 100, True),
        )
        for d in c.items("decision", status="pending", type="link", idea=target):
            if d["details"] == scope and d["expires"] > time.time():
                return d
        return self._decision(
            c,
            "link",
            target or c.pid,
            ("替换" if old else "关联") + ("主会话 · " + idea["name"] if idea else "项目总管"),
            scope,
            target,
            idea["revision"] if idea else None,
            seconds=1800,
        )

    def _link(self, c, d):
        s = d["details"]
        if d["idea"]:
            c.get(d["idea"], "idea", d["subject_rev"])
        old = c.items("binding", idea=d["idea"], active=True)
        require((old[0]["id"] if old else None) == s["replace"], "关联已改变", "STALE_REVISION")
        if old:
            self._unlink(c, old[0])
        return self._save_binding(c, d["idea"], s, decision=d["id"])

    def _save_binding(self, c, idea, s, *, decision=None, desktop=None):
        # 自动创建只能首次关联本机刚创建的空线程。替换、恢复仍走关联审批。
        require(not c.items("binding", idea=idea, active=True), "已有有效会话", "CONFLICT")
        require(
            (s["role"] == "agent" if idea else s["role"] == "manager")
            and bool(decision) != bool(desktop),
            "会话角色或关联来源无效",
            "SCOPE_DENIED",
        )
        if desktop:
            require(not c.items("binding", idea=idea), "曾关联过会话，请手动核对", "CONFLICT")
        require(
            s.get("session_key")
            and not c.one(
                "SELECT 1 FROM objects WHERE kind='binding' AND json_extract(data,'$.active')=1 "
                "AND json_extract(data,'$.session_key')=?",
                (s["session_key"],),
            ),
            "该客户端已在其他会话中使用",
            "CONFLICT",
        )
        require(
            not c.one(
                "SELECT 1 FROM objects WHERE kind='binding' AND json_extract(data,'$.active')=1 "
                "AND json_extract(data,'$.thread')=?",
                (s["thread"],),
            ),
            "会话已绑定其他对象",
            "CONFLICT",
        )
        b = c.create(
            "binding",
            dict(
                idea=idea,
                role=s["role"],
                thread=s["thread"],
                active=True,
                mode="t3",
                verified=True,
                decision=decision,
                desktop=desktop,
                session_key=s.get("session_key"),
            ),
        )
        seq = c.event("session.linked", idea or c.pid, binding=b["id"], mode="t3", automatic=bool(desktop))
        if idea and decision:
            wake(c, idea, seq, b["id"], "handoff")
        return b

    def _unlink(self, c, old):
        c.update(old, active=False, ended=now())
        c.db.execute(
            "UPDATE authorities SET dead=1 WHERE project=? AND json_extract(scope,'$.thread')=?",
            (c.pid, old["thread"]),
        )
        for row in c.items("wake", binding=old["id"]):
            if row["status"] in ("queued", "blocked"):
                c.update(row, status="cancelled", reason="关联已撤销")
        c.event("session.unlinked", old["id"], idea=old.get("idea"))

    def session_unlink(self, c, a):
        c.require_human()
        b = c.get(a["id"], "binding", a["revision"])
        require(b["active"], "会话已解绑")
        self._unlink(c, b)
        return {"revoked": True}

    def _special_approval(self, c, d):
        k, scope = d["type"], d["details"]
        if k=="direction":
            c.require_human()
            idea=c.get(d["idea"],"idea",d["subject_rev"])
            require(idea["status"]=="active","方向已发生变化","STALE_REVISION")
            c.update(idea,**scope["changes"])
            for task in c.items("task",idea=idea["id"]):
                if task.get("autonomous") and task["status"] in ("queued","running","leased"):
                    self.cancel(c,task,"研究者已变更方向或要求")
            c.event("direction.changed",idea["id"],decision=d["id"])
        elif k == "notify":
            b = c.get(d["subject"], "binding", d["subject_rev"])
            require(
                c.one(
                    "SELECT 1 FROM controllers WHERE project=? AND controller=? AND expires>?",
                    (c.pid, scope["controller"], time.time()),
                ),
                "当前交互已结束",
                "STALE_REVISION",
            )
            require(b["active"] and not c.project()["stopped"], "关联已结束", "STALE_REVISION")
            c.update(
                b,
                interactive_wake={
                    **scope,
                    "until": time.time() + 60 * scope["minutes"],
                    "decision": d["id"],
                },
            )
        elif k == "probe_limit":
            self.approve_probe_limit(c, d)
        elif k == "credit":
            c.get(d["idea"], "idea", d["subject_rev"])
            require(
                scope["before"] == account(c, d["idea"], scope["simulated"]),
                "测算余额已变，请重新核对",
                "STALE_REVISION",
            )
            c.create("credit", {**scope, "seconds": round(scope["hours"] * HOUR), "decision": d["id"]})
        elif k == "manager" or k == "activation":
            self.idea_extend(
                c,
                dict(
                    id=d["idea"],
                    revision=d["subject_rev"],
                    **(scope["changes"] if k == "manager" else {"status": "active"}),
                ),
            )
        elif k == "local_import":
            from .local_imports import approve
            approve(c, d)
        elif k == "link":
            self._link(c, d)
        elif k == "control":
            c.check(c.project(), d["subject_rev"])
            from .storage import Context

            self.control_start(
                Context(c.store, c.db, c.pid, {**c.auth, "actor": scope["controller"]}, c.request),
                {},
            )
        elif k == "batch":
            self.batch_start(c, {**scope, "confirmed": True})
        elif k == "policy":
            self.policy_patch(c, scope["params"])
        else:
            require(False, "不支持该类型自动执行", "CAPABILITY_MISSING")

    def _after_review(self, c, d, a, approved):
        for row in c.items("delivery", decision=d["id"]) + c.items(
            "phone_delivery", decision=d["id"]
        ):
            if row["status"] in ("queued", "sent"):
                other = row.get("run") and row["run"] != c.auth.get("review_run")
                c.update(row, status="withdraw" if other else "closed", closed=now(), reason="")
        if d["idea"] and d["type"] not in ("link", "notify", "reconstruction", "local_import", "probe_limit"):
            wake(c, d["idea"], c.cutoff(), d["id"], "decision")
        if approved and a.get("run_selected") is True:
            require(d["type"] in ROUND_TYPES, "此审批不能直接运行")
            r = c.get(d["subject"], "round")
            p = c.project()
            require(
                not p["paused"] and not p["stopped"], "项目暂停中，不能直接启动", "NEEDS_APPROVAL"
            )
            jobs = self.experiment_enqueue(c, dict(round=r["id"], revision=r["revision"], all=True))
            # 明确批准并运行时仅允许经复核的合成 CPU 任务离开页面执行。
            args = {
                "tasks": [t["id"] for t in jobs["tasks"]],
                "seconds_budget": r["seconds_budget"],
                "timezone": "UTC",
                "expires": time.time() + min(43200, r["seconds_budget"] + 120),
                "on_stop": "save_cancel",
                "retries": 0,
            }
            preview = self.batch_preview(c, args)
            self.batch_start(c, {**args, "signature": preview["signature"], "confirmed": True})
