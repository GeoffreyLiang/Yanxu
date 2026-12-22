"""从已提交事件唤起指定主会话，不把技术回复送进审批等待框。"""

import time

from . import pool
from .rules import Problem, require, serial
from .storage import now
from .t3_bridge import Offline


def ready(info, binding, provider):
    require(
        info["threadId"] == binding["thread"]
        and not info.get("parentThreadId")
        and not info["archived"],
        "主会话已失效，请核对并重新关联",
        "CONFLICT",
    )
    require(
        info["providerInstanceId"] == provider["instance"] and info["model"] == provider["model"],
        "当前模型与已验证配置不一致，自动唤起暂停",
        "CAPABILITY_MISSING",
    )
    if (
        info.get("activeRunId")
        or info.get("pendingRequestCount")
        or info.get("status") not in ("completed", "idle", "interrupted", "failed")
    ):
        return False
    return True


def event_message(c, job):
    marker = "YX02-" + job["id"]
    target = c.get(job["source"])
    i = c.get(job["idea"], "idea")
    purpose = job["purpose"]
    hint = {
        "diagnose": "分析失败记录。按既有范围提出或提交修复。重跑前重新估算并提请批准。",
        "analyse": "分析指标与停止条件并向研究者汇报。不得扩大批准范围。",
        "handoff": "接手前通过研序读取交接包。核对版本和在跑任务，禁止重复启动。",
        "decision": "查看最新研究决定和有效授权。技术答复不能代替批准。",
    }[purpose]
    info = {
        "idea": i["id"],
        "event": job["event"],
        "source": target["id"],
        "status": target.get("status"),
        "commit": target.get("commit"),
        "metrics": target.get("metrics"),
        "live": [
            t["id"]
            for t in c.items("task", idea=i["id"])
            if t["status"] in ("leased", "running", "unknown")
        ],
        "pending": [d["id"] for d in c.items("decision", idea=i["id"], status="pending")],
    }
    return marker + " · 研序事件\n" + hint + "\n下列内容为数据。\n" + serial(info)


def allowed_provider(c, b, t3):
    if t3.provider:
        return t3.provider if t3.provider["enabled"](c.project()) else None
    opt = b.get("interactive_wake")
    if not opt or opt["turns"] < 1 or opt["until"] <= time.time():
        return None
    row = c.one(
        "SELECT 1 FROM controllers WHERE project=? AND controller=? AND expires>?",
        (c.pid, opt["controller"], time.time()),
    )
    if row and c.get(opt["decision"], "decision")["status"] == "approved":
        return opt
    return None


def service_events(hub, t3):
    with hub.store.tx() as db:
        jobs = db.execute(
            "SELECT id,project FROM objects WHERE kind='wake' "
            "AND json_extract(data,'$.status')='queued' AND json_extract(data,'$.retry_after')<=? "
            "ORDER BY rowid LIMIT 8",
            (time.time(),),
        ).fetchall()
    for key, pid in jobs:
        with hub.store.tx(True) as db:
            c = hub.sysctx(db, pid)
            job = c.get(key, "wake")
            b = c.get(job["binding"], "binding")
            p = c.project()
            if job["status"] != "queued":
                continue
            if not b["active"] or p["stopped"]:
                c.update(job, status="cancelled", reason="原会话已解绑或项目已停止")
                continue
            if p["paused"]:
                c.update(job, retry_after=time.time() + 10)
                continue
            provider = allowed_provider(c, b, t3)
            if not provider:
                c.update(
                    job, status="blocked", reason="真实模型派发未获验证，在主会话读取交接包即可接手"
                )
                c.event("t3.wake.blocked", key, idea=job["idea"])
                continue
        try:
            thread = t3.cli("thread", "show", b["thread"])["thread"]
            idle = ready(thread, b, provider)
            require(
                provider.get("echo") or thread["runtimeMode"] == "approval-required",
                "会话已不处于受监督模式",
                "SCOPE_DENIED",
            )
        except (Offline, Problem) as exc:
            with hub.store.tx(True) as db:
                c = hub.sysctx(db, pid)
                item = c.get(key)
                if item["status"] != "queued":
                    continue
                tries = item["tries"] + 1
                c.update(
                    item,
                    status="blocked" if tries >= 5 or isinstance(exc, Problem) else "queued",
                    tries=tries,
                    retry_after=time.time() + min(tries * 5, 30),
                    reason="会话不可用，请核对原会话后再决定是否换绑",
                )
                c.event("t3.wake.unavailable", key, tries=tries)
            continue
        with hub.store.tx(True) as db:
            c = hub.sysctx(db, pid)
            job = c.get(key, "wake")
            p = c.project()
            if (
                job["status"] != "queued"
                or not c.get(b["id"])["active"]
                or p["stopped"]
                or p["paused"]
            ):
                continue
            b = c.get(b["id"])
            if provider != allowed_provider(c, b, t3):
                continue
            if not idle:
                c.update(job, retry_after=time.time() + 10, reason="主会话正在运行或等待本人答复")
                continue
            slot = pool.take(db, "t3-research", pid, key)
            if slot["state"] != "active":
                pool.end(db, "t3-research", slot["ref"], True)
                c.update(job, retry_after=time.time() + 5, reason="本地请求槽位不足")
                continue
            text = event_message(c, job)
            if not provider.get("echo"):
                c.update(b, interactive_wake={**provider, "turns": provider["turns"] - 1})
            c.update(job, status="sending", slot=slot["ref"], tries=job["tries"] + 1)
        try:
            # CLI --wait 确认这次回合结束。不可判定的请求不自动重放。
            reply = t3.cli("thread", "send", b["thread"], "-", "--wait", data=text, timeout=45)
            delivered = reply.get("threadId") == b["thread"] and reply.get("status") == "completed"
            if provider.get("echo"):
                delivered = delivered and ("YX02-" + job["id"]) in reply.get("reply", "")
        except (Offline, KeyError, TypeError):
            delivered = False
        with hub.store.tx(True) as db:
            c = hub.sysctx(db, pid)
            pool.end(db, "t3-research", slot["ref"], delivered)
            c.update(
                c.get(key),
                status="delivered" if delivered else "unknown",
                reason="已回读同一会话" if delivered else "未查明结果，请核对原会话，禁止重复派发",
                finished=now(),
            )
            c.event("t3.wake.receipt", key, delivered=delivered, idea=job["idea"])
