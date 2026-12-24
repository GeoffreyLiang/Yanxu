"""限定批次、事实报告、事件游标与可回查研究上下文。"""

import time
from collections import Counter
from datetime import datetime, timezone
from html import escape
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .ideas import field
from .policies import effective
from .rounds import integer
from .rules import ACTIVE, TERMINAL, Problem, fingerprint, require, serial
from .safety import contained, scrub
from .storage import now

LABELS = {
    "reconstruction": "重建验收",
    "succeeded": "运行成功",
    "failed": "失败",
    "queued": "排队",
    "running": "运行中",
    "leased": "准备启动",
    "waiting": "等待决策",
    "cancelled": "取消",
    "unknown": "待核实",
    "runnable": "可运行",
    "planned": "待集成",
    "conflict": "存在冲突",
    "idea": "新想法",
    "inherit": "继承审批",
    "round": "实验轮次",
    "next_round": "下一轮",
    "scope": "范围变更",
    "high_gpu": "高消耗训练",
    "question": "研究问题",
}


def display_time(value, zone):
    if not value:
        return "未知"
    try:
        tz = timezone.utc if zone == "UTC" else ZoneInfo(zone)
    except (ValueError, ZoneInfoNotFoundError):
        tz = timezone.utc
        zone = "UTC"
    return datetime.fromisoformat(value).astimezone(tz).strftime("%Y-%m-%d %H:%M:%S") + " " + zone


def title_line(value):
    return escape(str(value)).replace("\n", " ").replace("\r", " ")


def compare_attempts(facts):
    """同轮同提交、数据、协议与种子一致时，以首个成功尝试为对照，只呈现差值。"""
    references = {}
    for t in facts:
        if t["status"] != "succeeded" or not t["metrics"]:
            continue
        key = tuple(
            t[x]
            for x in (
                "round",
                "commit",
                "dataset_blob",
                "protocol",
                "split",
                "seed",
                "environment",
                "weights",
            )
        )
        if key not in references:
            references[key] = t
            continue
        control = references[key]
        same = t["metrics"].keys() & control["metrics"].keys()
        contrasts = {k: round(t["metrics"][k] - control["metrics"][k], 10) for k in sorted(same)}
        if contrasts:
            t["comparison"] = {
                "reference": control["id"],
                "attempt": control["attempt"],
                "difference": contrasts,
            }


def fact_report(c, batch=None, final=False):
    tasks = c.items("task")
    decisions = c.items("decision")
    if batch:
        tasks = [t for t in tasks if t["id"] in batch["tasks"]]
        decisions = [d for d in decisions if d["idea"] in batch["ideas"] or not d["idea"]]
    cutoff = c.cutoff()
    facts = []
    for t in tasks:
        facts.append(
            {
                k: t.get(k)
                for k in (
                    "id",
                    "idea",
                    "name",
                    "variant",
                    "round",
                    "commit",
                    "attempt",
                    "previous",
                    "config",
                    "dataset_blob",
                    "split",
                    "protocol",
                    "environment",
                    "weights",
                    "seed",
                    "device",
                    "seconds",
                    "peak_kib",
                    "started",
                    "finished",
                    "status",
                    "reason",
                    "failure",
                    "exit",
                    "metrics",
                    "pre",
                    "post",
                    "goal_hit",
                    "log",
                )
            }
        )
    compare_attempts(facts)
    payload = {
        "cutoff": cutoff,
        "generated": now(),
        "project": c.pid,
        "title": c.project()["name"],
        "batch": batch["id"] if batch else None,
        "final": final,
        "timezone": batch["timezone"] if batch else "UTC",
        "demo": c.project()["fixture"],
        "reason": (batch.get("reason") or "仍在运行") if batch else "截至当前事件的事实记录",
        "facts": facts,
        "counts": dict(Counter(t["status"] for t in facts)),
        "retries": sum(1 for t in facts if t["previous"]),
        "elapsed_sum": round(sum(t.get("seconds") or 0 for t in facts), 4),
        "window_start": batch.get("since") if batch else None,
        "pending": [
            {k: x.get(k) for k in ("id", "type", "idea", "title", "expires")}
            for x in decisions
            if x["status"] == "pending"
        ],
        "works": [
            {
                "id": w["id"],
                "name": w["name"],
                "status": w["status"],
                "commit": w.get("commit"),
                "proof": w.get("receipt"),
            }
            for w in c.items("work")
        ]
        if not batch
        else [],
        "conclusions": [
            {
                k: i.get(k)
                for k in ("id", "name", "conclusion", "conclusion_evidence", "conclusion_scope")
            }
            for i in c.items("idea")
            if (not batch or i["id"] in batch["ideas"]) and i.get("conclusion_evidence")
        ],
        "peak_kib": max([t.get("peak_kib") or 0 for t in tasks] + [0]) or None,
        "gpu_peak_mib": None,
        "notes": "未测字段为未知。任务成功只表示程序与输出通过核验，研究结论由研究者提交。",
    }
    return scrub(payload)


def markdown(report):
    zone = report.get("timezone", "UTC")
    totals = "，".join(
        f"{LABELS.get(key, key)} {n} 次" for key, n in report.get("counts", {}).items()
    )
    lines = [
        "# "
        + title_line(report["title"])
        + " · "
        + ("批次结报" if report["final"] else "阶段报告"),
        "",
        ("**合成样例**　" if report.get("demo") else "")
        + "截至事件 #"
        + str(report["cutoff"])
        + "　"
        + display_time(report["generated"], zone),
        "",
        report["reason"],
        "",
        report["notes"],
        "",
        "## 汇总",
        "",
        (totals or "尚无实验")
        + "。待处理 "
        + str(len(report["pending"]))
        + " 项，修复重试 "
        + str(report.get("retries", 0))
        + " 次。",
        "",
        "累计作业耗时 "
        + str(report.get("elapsed_sum", "未知"))
        + " 秒，单次峰值内存 "
        + str(report.get("peak_kib") or "未知")
        + " KiB，GPU 峰值未知。",
        "",
        "## 实验与证据",
        "",
    ]
    for t in report["facts"]:
        lines.extend(
            [
                "### "
                + title_line(t["name"])
                + " · 尝试 "
                + str(t["attempt"])
                + " · "
                + LABELS.get(t["status"], t["status"]),
                "",
                "- " + t["id"] + "　" + t["reason"],
                "- 提交 " + t["commit"] + "，轮次 " + t["round"],
                "- 环境 "
                + t["environment"]
                + "，设备 "
                + t["device"].upper()
                + "，权重 "
                + t["weights"],
                "- 参数 " + serial(t["config"]) + "，随机种子 " + str(t["seed"]),
                "- 数据版本 "
                + str(t["dataset_blob"])
                + "，划分 "
                + t["split"]
                + "，协议 "
                + t["protocol"],
                "- 结果 "
                + serial(t.get("metrics") or "未知")
                + "，耗时 "
                + str(t["seconds"] if t.get("seconds") is not None else "未知")
                + " 秒",
                "- 峰值内存 " + str(t.get("peak_kib") or "未知") + " KiB，GPU 峰值未知",
                "- 检查点 "
                + str(t.get("pre") or "待执行")
                + " → "
                + str(t.get("post") or "未结束")
                + ("，关联失败尝试 " + str(t["previous"]) if t.get("previous") else ""),
                "",
            ]
        )
        if t.get("comparison"):
            diff = t["comparison"]
            lines.extend(
                [
                    "同轮、同提交与相同协议下，相对尝试 "
                    + str(diff["attempt"])
                    + " 的差值为 "
                    + serial(diff["difference"])
                    + "。对照记录 "
                    + diff["reference"]
                    + "。",
                    "",
                ]
            )
        if t.get("failure"):
            lines.extend(
                [
                    "失败类别 "
                    + str(t["failure"])
                    + "。退出码 "
                    + str(t.get("exit"))
                    + "，请按尝试编号回查诊断。",
                    "",
                ]
            )
    lines += ["## 待审与提问", ""] + [
        "- " + LABELS.get(d["type"], d["type"]) + " · " + title_line(d["title"]) + "　" + d["id"]
        for d in report["pending"]
    ]
    if not report["pending"]:
        lines.append("无待处理事项")
    lines += ["", "## 成果", ""] + [
        "- "
        + title_line(w["name"])
        + "　"
        + LABELS.get(w["status"], w["status"])
        + "　"
        + str(w.get("commit") or "待集成")
        for w in report["works"]
    ]
    if not report["works"]:
        lines.append("当前报告范围内没有集成工程。")
    lines += ["", "## 科研结论", ""] + [
        "- "
        + r["name"]
        + " · "
        + r["conclusion"]
        + "　"
        + str(r.get("conclusion_scope"))
        + "　"
        + ", ".join(r["conclusion_evidence"])
        for r in report["conclusions"]
    ]
    if not report["conclusions"]:
        lines.append("暂无已登记的研究结论。")
    return "\n".join(lines) + "\n"


class Reports:
    def _make_report(self, c, batch=None, final=False):
        facts = fact_report(c, batch, final)
        rep = c.create(
            "report", dict(batch=facts["batch"], final=final, cutoff=facts["cutoff"], facts=facts)
        )
        dest = c.store.root / "reports" / (rep["id"] + ".md")
        dest.write_text(markdown(facts), encoding="utf8")
        c.event("report.created", rep["id"], cutoff=facts["cutoff"], final=final)
        return rep

    def report_get(self, c, a):
        if a.get("id"):
            return c.get(a["id"], "report")
        batch = c.get(a["batch"], "batch") if a.get("batch") else None
        return {"facts": fact_report(c, batch)}

    def report_save(self, c, a):
        c.require_human()
        return self._make_report(c, c.get(a["batch"], "batch") if a.get("batch") else None)

    def batch_preview(self, c, a):
        c.require_human()
        p = c.project()
        require(
            p["fixture"] and self.cpu_isolated,
            "外部能力未完成验收。目前仅允许隔离合成 CPU 样例批次。",
            "CAPABILITY_MISSING",
        )
        require(
            not c.items("batch", status="active") and not c.items("batch", status="stopping"),
            "已有未结束批次",
        )
        require(not p["stopped"], "请先恢复项目")
        require(not any(t["status"] in ACTIVE for t in c.items("task")), "请先核实当前运行")
        task_ids = a["tasks"]
        require(
            isinstance(task_ids, list) and task_ids and len(set(task_ids)) == len(task_ids),
            "请选择明确的排队任务",
        )
        jobs = [c.get(k, "task") for k in task_ids]
        require(
            all(t["status"] == "queued" and t["device"] == "cpu" for t in jobs),
            "只允许未启动的 CPU 候选",
        )
        from .sample import verified_sample

        for t in jobs:
            require(
                verified_sample(c.repo, self.resources, t),
                "仅内置、未改变的合成 CPU 方案可以参加演练",
                "CAPABILITY_MISSING",
            )
            self._inputs(c, c.get(t["round"], "round"), t["commit"])
            require(
                set(t["depends"])
                <= set(task_ids) | {x["id"] for x in c.items("task", status="succeeded")},
                "缺少前置任务",
            )
        seconds = integer(a["seconds_budget"], 1, 43200, "批次总秒数")
        require(sum(t["timeout"] for t in jobs) <= seconds, "所有选中任务的最坏时长将超过批次预算")
        expiry = a["expires"]
        require(
            type(expiry) in (float, int) and time.time() < expiry <= time.time() + 43201,
            "截止时间应在未来 12 小时以内",
        )
        zone = field(a, "timezone", 100)
        try:
            timezone.utc if zone == "UTC" else ZoneInfo(zone)
        except (ZoneInfoNotFoundError, ValueError):
            raise Problem("INVALID", "时区无效")
        require(
            a["on_stop"] == "save_cancel" and a["retries"] == 0,
            "本地样例批次仅允许保存诊断后停止，不自动重试",
        )
        scope = {
            "project_id": c.pid,
            "tasks": task_ids,
            "ideas": sorted({t["idea"] for t in jobs}),
            "rounds": sorted({t["round"] for t in jobs}),
            "signatures": [t["signature"] for t in jobs],
            "actions": ["cpu.run", "report"],
            "expires": expiry,
            "seconds_budget": seconds,
            "retries": 0,
            "on_stop": "save_cancel",
            "timezone": zone,
            "max_jobs": len(jobs),
        }
        return {**scope, "signature": fingerprint(scope)}

    def batch_start(self, c, a):
        pre = self.batch_preview(c, a)
        require(
            a.get("confirmed") is True and a["signature"] == pre["signature"],
            "请重新核对批次范围",
            "STALE_REVISION",
        )
        c.db.execute("DELETE FROM controllers WHERE project=?", (c.pid,))
        b = c.create("batch", dict(**pre, status="active", since=c.cutoff(), reason=""))
        for key in b["tasks"]:
            c.update(c.get(key, "task"), batch=b["id"])
        p = c.project()
        if p["paused"]:
            c.save_project({"paused": False}, p["revision"])
        c.event("batch.started", b["id"], tasks=b["tasks"], expires=b["expires"])
        return b

    def batch_revoke_by_shutdown(self, c, b):
        c.update(b, status="stopping", reason="服务停止")
        for key in b["tasks"]:
            job = c.get(key, "task")
            if not job.get("cancel_requested"):
                self.cancel(c, job, "服务停止")

    def batch_revoke(self, c, a):
        c.require_human()
        b = c.get(a["id"], "batch", a["revision"])
        require(b["status"] == "active", "批次不在运行")
        b = c.update(b, status="stopping", reason="研究者撤销")
        for key in b["tasks"]:
            self.cancel(c, c.get(key, "task"), "研究者撤销批次")
        c.event("batch.revoked", b["id"])
        return b

    def review_batches(self, c):
        for b in c.items("batch"):
            if b["status"] not in ("active", "stopping"):
                continue
            jobs = [c.get(key, "task") for key in b["tasks"]]
            ending = b["status"] == "stopping" or b["expires"] <= time.time()
            if ending:
                if b["status"] != "stopping":
                    b = c.update(b, status="stopping", reason="授权到期")
                for job in jobs:
                    if not job.get("cancel_requested"):
                        self.cancel(c, job, b["reason"])
                jobs = [c.get(key, "task") for key in b["tasks"]]
            no_active = not any(t["status"] in ACTIVE for t in jobs)
            blocked_now = False
            if not ending and no_active and not c.project()["paused"]:
                candidates = [t for t in jobs if t["status"] == "queued"]
                ok = False
                for t in candidates:
                    try:
                        self.dispatch_check(c, t, b)
                        ok = True
                        break
                    except (Problem, OSError, ValueError):
                        pass
                blocked_now = bool(candidates) and not ok
            stuck = (
                blocked_now
                or bool(jobs)
                and all(
                    t["status"] in TERMINAL
                    or t["status"] == "waiting"
                    or (
                        t["status"] == "queued"
                        and any(
                            c.get(k, "task")["status"] in ("failed", "cancelled")
                            for k in t["depends"]
                        )
                    )
                    for t in jobs
                )
            )
            if stuck:
                for t in jobs:
                    if t["status"] in ("waiting", "queued"):
                        self.cancel(c, t, "其余任务全部阻塞")
                blocked = any(t["status"] not in TERMINAL for t in jobs)
                b = c.update(
                    b,
                    status="ended",
                    finished=now(),
                    reason=b["reason"] or ("全部阻塞" if blocked else "批次内任务已结束"),
                )
                c.event("batch.finished", b["id"], reason=b["reason"])
                self._make_report(c, b, True)

    def memory_add(self, c, a):
        idea = c.get(a["idea"], "idea")
        category = a["category"]
        require(
            category in ("hypothesis", "failure", "review", "summary", "correction", "decision"),
            "摘要类型无效",
        )
        sources = a.get("sources", [])
        require(sources or category == "hypothesis", "记忆必须提供来源")
        for key in sources:
            obj = c.get(key)
            require(
                (obj["id"] == idea["id"] or obj.get("idea") == idea["id"])
                and obj["kind"]
                in (
                    "idea",
                    "task",
                    "memory",
                    "decision",
                    "checkpoint",
                    "reference",
                    "message",
                    "evidence",
                ),
                "记忆来源不匹配",
                "SCOPE_DENIED",
            )
        if category == "correction":
            require(any(c.get(k)["kind"] == "memory" for k in sources), "请指向被修正的摘要")
        seq = c.event("memory.appended", idea["id"], category=category, sources=sources)
        return c.summarize(idea["id"], field(a, "text"), category, seq, sources=sources)

    def context_get(self, c, a):
        i = c.get(a["idea"], "idea")
        v = c.get(a["variant"], "variant") if a.get("variant") else None
        if v:
            require(v["idea"] == i["id"], "上下文方案不匹配", "SCOPE_DENIED")
        budget = integer(a.get("budget", 6000), 128, 65536, "上下文字节数")
        depth = integer(a.get("depth", 0), 0, 2, "执行层级")
        tasks = c.items("task", idea=i["id"])
        if v:
            tasks = [t for t in tasks if t["variant"] == v["id"]]
        live = [t for t in tasks if t["status"] not in TERMINAL]
        rights = c.auth.get("actions", []) if c.auth["role"] != "human" else ["研究者交互"]
        scope = {
            "goal": i["goal"],
            "constraints": i["constraints"],
            "acceptance": i["acceptance"],
            "management": i["status"],
            "allowed_actions": rights,
            "forbidden": ["禁止自批", "禁止未授权训练", "禁止扩大范围"],
            "workspace": v["path"] if v else "只读",
            "limits": effective(c)[-1]["effective"],
            "rounds": [
                {
                    k: r.get(k)
                    for k in (
                        "id",
                        "status",
                        "max_count",
                        "retries",
                        "seconds_budget",
                        "timeout",
                        "space",
                        "stop_rule",
                    )
                }
                for r in c.items("round", idea=i["id"])
                if r["status"] == "approved" and (not v or r["variant"] == v["id"])
            ],
        }
        out = {"L0": scope, "cutoff": c.cutoff(), "truncated": False}

        def size():
            return len(serial(out).encode())

        require(
            size() <= budget,
            "授权与约束无法完整载入，请增加预算",
            "CONTEXT_BUDGET",
            required=size(),
        )
        if depth:
            require(v, "子孙任务需指定独立工作区")
            out["assignment"] = {
                "commit": v["commit"],
                "task_goal": a.get("assignment") or i["goal"],
                "return": "结论、证据引用、风险和后续动作",
            }
            require(size() <= budget, "派生任务超出预算", "CONTEXT_BUDGET")
            return out
        scene = {
            "commit": v["commit"] if v else i.get("start", c.project()["base"]),
            "variant_revision": v["revision"] if v else None,
            "guidance": i["guidance"],
            "live": [{k: t[k] for k in ("id", "status", "reason")} for t in live],
            "pending": [x["id"] for x in c.items("decision", idea=i["id"], status="pending")],
            "inheritance": [
                {"snapshot": x["snapshot"], "take": x["take"]}
                for x in c.edges()
                if x["child"] == i["id"]
            ],
            "evidence": [x["id"] for x in tasks[-6:]],
            "next": "先对账运行中任务，再查看待审事项",
        }
        out["L1"] = scene
        if size() > budget:
            out.pop("L1")
            out["truncated"] = True
            return out
        out["L2"] = []
        if size() > budget:
            out.pop("L2")
            out["truncated"] = True
            return out
        memories = c.items("memory", idea=i["id"])
        amended = {
            k for m in memories if m["category"] == "correction" for k in m.get("sources", [])
        }
        for m in reversed(memories[-8:]):
            out["L2"].append(
                {
                    "id": m["id"],
                    "event": m.get("event"),
                    "text": m["text"][:450],
                    "category": m["category"],
                    "corrected": m["id"] in amended,
                    "sources": m.get("sources") or [m.get("source")],
                }
            )
            if size() > budget:
                out["L2"].pop()
                out["truncated"] = True
                break
        if len(memories) > len(out["L2"]):
            out["truncated"] = True
        return out

    def trace_search(self, c, a):
        size = integer(a.get("limit", 30), 1, 100, "每页条数")
        cursor = integer(a.get("cursor", 0), 0, 2**53, "事件游标")
        clauses = ["project=?", "seq>?"]
        values = [c.pid, cursor]
        for k, cond in [
            ("target", "target=?"),
            ("topic", "topic=?"),
            ("since", "created>=?"),
            ("until", "created<=?"),
        ]:
            if a.get(k):
                clauses.append(cond)
                values.append(a[k])
        if a.get("q"):
            clauses.append("instr(lower(topic||' '||data),lower(?))>0")
            values.append(a["q"])
        where = " AND ".join(clauses)
        total = c.one("SELECT COUNT(*) FROM events WHERE " + where, values)[0]
        rows = [
            c.unpack(r)
            for r in c.db.execute(
                "SELECT * FROM events WHERE " + where + " ORDER BY seq LIMIT ?", (*values, size)
            )
        ]
        return {
            "items": rows,
            "next": rows[-1]["seq"] if rows else cursor,
            "remaining": max(0, total - len(rows)),
            "cutoff": c.cutoff(),
        }

    def log_get(self, c, a):
        t = c.get(a["task"], "task")
        offset = integer(a.get("offset", 0), 0, 2097152, "日志游标")
        stream = "stderr" if a.get("stream") == "stderr" else "stdout"
        p = contained(c.repo.root, "runs/" + t["id"] + "/" + stream, False)
        content=""
        if p.is_file():
            with p.open("rb") as stream:
                content=scrub(stream.read(1048576).decode("utf8","replace"))
        end = min(len(content), offset + 2000)
        return {
            "content": content[offset:end],
            "next": end,
            "remaining": len(content) - end,
            "stream": stream,
        }
