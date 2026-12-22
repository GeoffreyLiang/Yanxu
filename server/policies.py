"""全局、项目、任务的约束。保存请求与实际可用模型分开。"""

import json
import secrets
import time

from .capacity import (
    LEVELS,
    agent_reason,
    apply_policy,
    defaults,
    valid_number,
)
from .ideas import field
from .rules import ACTIVE, Problem, fingerprint, require, serial
from .storage import now, secure_hash, uid


def merge(base, changes):
    result = {**base, **changes}
    if "roles" in changes:
        result["roles"] = {**base.get("roles", {})}
        for role, s in changes["roles"].items():
            result["roles"][role] = {**result["roles"].get(role, {}), **s}
    return result


def key_for(pid, scope, task):
    if scope == "global":
        return "policy:global"
    if scope == "project":
        return "policy:" + pid
    require(scope == "task" and task, "需要明确参数层级与任务")
    return "policy:" + pid + ":" + task


def setting(c, key):
    row = c.one("SELECT revision,data FROM settings WHERE name=?", (key,))
    return (row["revision"], json.loads(row["data"])) if row else (0, {})


def effective(c, scope="project", task=None, replacement=None):
    previous = None
    paths = []
    if task:
        c.get(task, "task")
    for s in ("global", "project", "task"):
        key = key_for(c.pid, s, task)
        revision, saved = setting(c, key)
        if s == scope and replacement is not None:
            saved = replacement
        result = apply_policy(previous or defaults(), saved, previous)
        paths.append({"scope": s, "revision": revision, "saved": saved, "effective": result})
        previous = result
        if s == scope:
            break
    return paths


class Policies:
    def policy_get(self, c, a):
        scope = a.get("scope", "project")
        paths = effective(c, scope, a.get("task"))
        return {
            **paths[-1],
            "layers": paths,
            "available": self.models,
            "model_status": "未验证可调用模型，配置只保存意向"
            if not self.models
            else "仅显示经验证适配器",
            "boundary": "新派发采用新上限。已运行任务不强杀。模型在下次安全调用前重新核实。",
        }

    def policy_preview(self, c, a):
        c.require_human()
        current = self.policy_get(c, a)
        require(
            current["revision"] == a["revision"],
            "参数已有更新，请比较新值",
            "STALE_REVISION",
            latest=current,
        )
        changes = a["changes"]
        require(isinstance(changes, dict), "配置应为对象")
        saved = changes if a.get("replace") else merge(current["saved"], changes)
        scope, tid = a["scope"], a.get("task")
        paths = effective(c, scope, tid, saved)
        blocked = []
        for role, f in paths[-1]["effective"]["roles"].items():
            if f["model"] and f["effort"] not in self.models.get(f["model"], []):
                blocked.append(role + " 的模型或档位不可用，不会替换")
        if paths[-1]["effective"]["backfill"] and not self.gpu_enforced:
            blocked.append("GPU 执行未验收，补位关闭")
        impacted = [
            r["id"]
            for r in c.items("task")
            if r["status"] in ACTIVE + ("queued", "waiting") and (not tid or tid == r["id"])
        ]
        if scope == "global":
            impacted = [
                row["id"]
                for row in c.db.execute(
                    "SELECT id FROM objects WHERE kind='task' AND json_extract(data,'$.status') IN ('queued','waiting','running','leased','unknown')"
                )
            ]
        obj = dict(
            before=current["effective"],
            after=paths[-1]["effective"],
            saved=saved,
            parent_revisions=[x["revision"] for x in paths],
            affected=impacted,
            blocked=blocked,
            scope=scope,
            task=tid,
        )
        return {**obj, "signature": fingerprint(obj)}

    def policy_patch(self, c, a):
        pre = self.policy_preview(c, a)
        require(
            a.get("signature") == pre["signature"],
            "受影响任务或参数已变化",
            "STALE_REVISION",
            preview=pre,
        )
        key = key_for(c.pid, a["scope"], a.get("task"))
        rev = a["revision"] + 1
        c.db.execute(
            "INSERT INTO settings VALUES(?,?,?,?,?) ON CONFLICT(name) DO UPDATE SET revision=excluded.revision,"
            "data=excluded.data,editor=excluded.editor,updated=excluded.updated",
            (key, rev, serial(pre["saved"]), c.actor, now()),
        )
        c.event(
            "policy.changed",
            a.get("task") or c.pid,
            scope=a["scope"],
            revision=rev,
            before=pre["before"],
            after=pre["after"],
            affected=pre["affected"],
        )
        return {**self.policy_get(c, a), "blocked": pre["blocked"], "affected": pre["affected"]}

    def control_start(self, c, a):
        c.require_human()
        p = c.project()
        require(not p["stopped"], "项目已停止，请明确恢复")
        grace = effective(c)[-1]["effective"]["grace"]
        until = time.time() + grace
        c.db.execute("INSERT OR REPLACE INTO controllers VALUES(?,?,?)", (c.actor, c.pid, until))
        c.event("control.granted", c.pid, seconds=grace)
        return {"until": until, "grace": grace}

    def control_beat(self, c, a):
        grace = effective(c)[-1]["effective"]["grace"]
        until = time.time() + grace
        n = c.db.execute(
            "UPDATE controllers SET expires=? WHERE controller=? AND project=? AND expires>?",
            (until, c.actor, c.pid, time.time()),
        ).rowcount
        require(n, "交互授权已过期，需重新启动", "NEEDS_APPROVAL")
        return {"until": until, "grace": grace}

    def control_end(self, c, a):
        c.db.execute("DELETE FROM controllers WHERE project=? AND controller=?", (c.pid, c.actor))
        for b in c.items("binding", active=True):
            if (b.get("interactive_wake") or {}).get("controller") == c.actor:
                c.update(b, interactive_wake=None)
        c.event("control.ended", c.pid)
        return {"ended": True}

    def session_bind(self, c, a):
        c.require_human()
        idea = c.get(a["idea"], "idea", a["revision"])
        thread = field(a, "thread", 160)
        bindings = c.items("binding", idea=idea["id"], active=True)
        if bindings:
            old = bindings[0]
            if old["thread"] == thread:
                return old
            require(
                a.get("replace") == old["id"] and a.get("confirmed") is True,
                "需要明确确认替换旧关联，历史会保留",
                "CONFLICT",
            )
            c.update(old, active=False, ended=now())
            c.db.execute(
                "UPDATE authorities SET dead=1 WHERE project=? AND json_extract(scope,'$.idea')=?",
                (c.pid, idea["id"]),
            )
        require(
            not c.one(
                "SELECT id FROM objects WHERE kind='binding' AND json_extract(data,'$.thread')=? AND json_extract(data,'$.active')=1",
                (thread,),
            ),
            "会话已有其他项目或 Idea 关联",
            "CONFLICT",
        )
        b = c.create(
            "binding",
            dict(idea=idea["id"], thread=thread, active=True, mode="manual", verified=False),
        )
        c.event("session.linked", idea["id"], binding=b["id"], mode="manual")
        return b

    def grant_issue(self, c, a):
        c.require_human()
        c.project()
        role = a.get("role", "agent")
        require(role in ("agent", "manager", "memory", "review"), "角色无效")
        idea = a.get("idea") or None
        task = a.get("task") or None
        variant = a.get("variant") or None
        if idea:
            c.get(idea, "idea")
        if task:
            require(c.get(task, "task")["idea"] == idea, "任务不属于该 Idea", "SCOPE_DENIED")
        if variant:
            require(c.get(variant, "variant")["idea"] == idea, "方案不属于该 Idea", "SCOPE_DENIED")
        allowed = set(self.role_actions[role])
        actions = a.get("actions", [])
        require(actions and set(actions) <= allowed, "不允许的 Agent 权限", "SCOPE_DENIED")
        if set(actions) & {
            "variant.save",
            "variant.promote",
            "round.propose",
            "round.list",
            "experiment.enqueue",
        }:
            require(variant and idea, "请先限定可操作的方案与想法", "SCOPE_DENIED")
        if "variant.save" in actions:
            require(variant and idea, "写入需固定方案与想法")
            require(
                not c.writer_for(variant), "此方案已分配给其他写入者，请复制为独立方案", "CONFLICT"
            )
        if not idea:
            require(not set(actions) - {"idea.propose", "project.summary"}, "未指定 Idea")
        require(valid_number(a.get("minutes"), 1, 60, True), "授权时间须在 1 到 60 分钟之间")
        origin = field(a, "thread", 160, True)
        if origin and idea:
            require(
                any(b["thread"] == origin for b in c.items("binding", active=True, idea=idea)),
                "需先由用户关联当前会话",
            )
        scope = {
            "role": role,
            "task": task,
            "idea": idea,
            "variant": variant,
            "actions": actions,
            "thread": origin,
        }
        secret = secrets.token_urlsafe(32)
        actor = uid(role)
        expiry = time.time() + a["minutes"] * 60
        c.db.execute(
            "INSERT INTO authorities VALUES(?,?,?,?,?,0)",
            (secure_hash(secret), actor, c.pid, serial(scope), expiry),
        )
        c.event("grant.issued", actor, actions=actions, idea=idea, expires=expiry)
        return {"access_once": secret, "actor": actor, "expires": expiry}

    def grant_revoke(self, c, a):
        c.require_human()
        n = c.db.execute(
            "UPDATE authorities SET dead=1 WHERE actor=? AND project=?", (a["target_actor"], c.pid)
        ).rowcount
        require(n, "授权不存在", "NOT_FOUND")
        for task in c.items("task", grant_actor=a["target_actor"]):
            if task["status"] in ACTIVE + ("queued", "waiting"):
                self.cancel(c, task, "发起授权已撤销")
        c.event("grant.revoked", a["target_actor"])
        return {"revoked": True}

    def run_spawn(self, c, a):
        c.require_human()
        task = c.get(a["task"], "task")
        parent = c.get(a["parent"], "run") if a.get("parent") else None
        if parent:
            require(parent["task"] == task["id"], "父任务不匹配", "SCOPE_DENIED")
        else:
            require(
                not any(
                    r["status"] in ACTIVE + ("waiting",) and r["depth"] == 0
                    for r in c.items("run", task=task["id"])
                ),
                "已有主运行",
                "QUOTA_BUSY",
            )
        policy = self.policy_get(c, {"scope": "task", "task": task["id"]})
        active = [
            r for r in c.items("run", task=task["id"]) if r["status"] in ACTIVE + ("waiting",)
        ]
        reason = agent_reason(policy["effective"], active, parent, self.models, a.get("role"))
        if reason:
            raise Problem("CAPABILITY_MISSING" if "模型" in reason else "QUOTA_BUSY", reason)
        require(self.agent_adapter is not None, "未接通真实模型入口", "CAPABILITY_MISSING")
        depth = parent["depth"] + 1 if parent else 0
        role = a.get("role") or LEVELS[depth]
        desired = policy["effective"]["roles"][role]
        require(
            task["status"] not in ("succeeded", "cancelled", "failed", "unknown"),
            "任务已结束或状态待核实",
        )
        return self.agent_adapter.reserve(c, task, parent, depth, role, desired, policy["revision"])
