"""方向内自主验证。只认服务端签发的冻结计划，保留旧人工决定。"""

from .rules import require, fingerprint
from .storage import now
from .ideas import field

DISK = 100_000_000_000
GPU_SECONDS = 8 * 3600
RETIRED = {
    "round",
    "next_round",
    "scope",
    "high_gpu",
    "reconstruction",
    "local_import",
    "probe_limit",
    "credit",
    "batch",
    "control",
    "notify",
}


def enabled(c):
    return getattr(c.store, "autonomous", False)


def notice(c, idea, code, message, **details):
    # 同一类提示合并，无工作流、无等待回复。
    matches = c.items("notice", idea=idea, code=code)
    fields = dict(message=message, details=details, at=now())
    if matches:
        last = matches[-1]
        if last["details"] == details and last["message"] == message:
            return last
        return c.update(last, count=last["count"] + 1, **fields)
    n = c.create("notice", dict(idea=idea, code=code, count=1, **fields))
    c.event("validation.notice", n["id"], idea=idea, code=code)
    return n


def migrate(hub):
    """只归档未执行的旧请求。既有 CPU 队列和旧唤起不继承自动执行权。"""
    with hub.store.tx(True) as db:
        for (pid,) in db.execute("SELECT id FROM projects").fetchall():
            c = hub.sysctx(db, pid)
            if not enabled(c):
                continue
            for d in c.items("decision", status="pending"):
                if d["type"] not in RETIRED:
                    continue
                c.update(
                    d, status="expired", reason="保留旧申请，重新核对后按新规则提交"
                )
                if d["type"] in {"round", "next_round", "scope", "high_gpu"}:
                    r = c.get(d["subject"], "round")
                    if r["status"] == "pending":
                        c.update(r, status="expired")
                for kind in ("delivery", "phone_delivery"):
                    for row in c.items(kind, decision=d["id"]):
                        if row["status"] in ("sent", "queued"):
                            c.update(
                                row, status="withdraw" if row.get("run") else "expired"
                            )
                c.event("validation.retired", d["id"], idea=d["idea"])
                notice(
                    c,
                    d["idea"],
                    "migration",
                    "旧申请已归档，请核对需要继续的工作。未自动执行。",
                    decision=d["id"],
                )
            for w in c.items("wake", status="queued"):
                if not w.get("autonomous"):
                    c.update(w, status="blocked", reason="旧唤起不重放")
            for t in c.items("task", status="queued"):
                if (
                    not t.get("autonomous")
                    and not t.get("batch")
                    and not t.get("legacy_hold")
                ):
                    c.update(t, legacy_hold=True, reason="旧队列保留，需重新核对并提交")
                    notice(
                        c,
                        t["idea"],
                        "legacy_hold",
                        "旧排队任务保留，重新核对后可提交新计划。",
                        task=t["id"],
                    )


def budget(c, idea, resource, value, reason):
    require(resource in ("cpu", "gpu", "disk", "api"), "预算类型错误")
    require(type(value) in (float, int) and 0 < value <= 10**15, "无效预算")
    if idea:
        c.get(idea, "idea")
    plans = c.items("allocation", idea=idea, resource=resource)
    current = (
        plans[-1]["amount"]
        if plans
        else dict(cpu=7200, gpu=2, disk=DISK, api=None)[resource]
    )
    after = max(current, value) if current is not None else None
    if resource == "gpu":
        after = min(8, after)
    if plans and current == after and (current is None or value <= current):
        return plans[-1]
    row = c.create(
        "allocation",
        dict(
            idea=idea,
            resource=resource,
            before=current,
            amount=after,
            requested=value,
            reason=reason,
            unlimited=resource == "api",
        ),
    )
    c.event(
        "budget.adjusted",
        row["id"],
        idea=idea,
        resource=resource,
        before=current,
        after=after,
    )
    notice(
        c,
        idea,
        "budget." + resource,
        "资源计划已更新，硬件及本机验证上限不变。",
        before=current,
        after=after,
        reason=reason,
    )
    return row


def disk_plan(c, idea, needed):
    if not idea or not enabled(c):
        return
    plans = c.items("allocation", idea=idea, resource="disk")
    limit = plans[-1]["amount"] if plans else DISK
    used = sum(
        x.get("bytes", 0)
        for x in c.items("reconstruction", idea=idea)
        if x["status"] not in ("cleaned", "failed")
    )
    used += sum(
        x["bytes"]
        for x in c.items("local_import", idea=idea)
        if x["manifest"].get("mode", "snapshot") == "snapshot"
        and x["status"] in ("ready", "queued")
    )
    from .storage import disk_used

    used += sum(
        disk_used(c.repo.root / "runs" / x["id"])
        for x in c.items("task", idea=idea)
        if x.get("path")
    )
    if used + needed > limit and c.store.space()["remaining"] >= needed:
        budget(c, idea, "disk", used + needed, "本地输出及导入的预计占用，单位字节")


def boundary(c, r):
    i = c.get(r["idea"], "idea")
    return fingerprint(
        [i[k] for k in ("goal", "direction", "constraints", "acceptance")]
    )


def signature(plan):
    # 任务标签、阶段、时长说明和重复点击不产生第二次执行。
    return fingerprint(
        {
            k: plan.get(k)
            for k in (
                "idea",
                "variant",
                "commit",
                "device",
                "command",
                "input_refs",
                "dataset_blob",
                "weights",
                "assets",
                "seed",
                "seed_flag",
                "candidates",
                "split",
                "protocol",
                "environment",
                "timeout",
                "target",
                "evaluation_files",
                "output_files",
                "retry_of",
                "boundary",
                "purpose",
                "cpu_runtime",
                "gpu_profile","memory_mib","gpu_seconds","checkpoint_mib","evidence_policy",
            )
        }
    )


def validate_plan(c, a, plan):
    role = c.auth["role"]
    require(
        role == "human"
        or (
            role == "agent"
            and c.auth.get("transport") == "t3-mcp"
            and c.auth["idea"] == plan["idea"]
        ),
        "只有本人和已绑定的主会话可自主派发",
        "SCOPE_DENIED",
    )
    require(not c.project()["stopped"], "项目已停止", "STOPPED")
    purpose = a.get("purpose", "validation")
    require(
        purpose
        in (
            "validation",
            "baseline",
            "optimization",
            "training",
            "inference",
            "finetune",
            "check",
            "evaluation",
        ),
        "未知用途",
    )
    split = a.get("split_role", "validation")
    require(split in ("training", "validation", "test"), "划分角色无效")
    import re

    independent = split == "test" or re.search(
        r"独立测试|正式测试|\btest\b", plan["split"].lower().replace("_", " ")
    )
    require(
        not (independent and purpose in ("training", "finetune", "optimization")),
        "禁止使用独立测试集训练或调参",
        "SCOPE_DENIED",
    )
    plan.update(
        boundary=boundary(c, plan),
        purpose=purpose,
        split_role=split,
        stage=field(a, "stage", 100, True) or "方法验证",
        branch=field(a, "branch", 100, True) or plan["variant"],
    )
    if purpose == "optimization":
        require(plan.get("target"), "优化试验需先登记关键指标和停止条件")
    if plan["device"] == "cpu":
        disk_plan(
            c,
            plan["idea"],
            len(plan["candidates"])
            * (len(plan.get("output_files") or plan.get("evaluation_files", [])) + 3)
            * (1 << 20),
        )
        plan["seconds_budget"] = max(
            plan["seconds_budget"], plan["timeout"] * len(plan["candidates"])
        )
        plan["cpu_policy"] = "host_load"


def auto_scope(c, r):
    record = c.get(r["scope_id"], "validation_scope")
    original = record["plan"]
    require(
        enabled(c)
        and record["round"] == r["id"]
        and r["status"] == "authorized"
        and original["device"] in ("cpu","gpu")
        and r["signature"] == fingerprint(original)
        and all(r.get(k) == v for k, v in original.items())
        and all(
            r.get(k) == original.get(k)
            for k in ("evaluation_files", "output_files", "input_refs")
        )
        and r["boundary"] == boundary(c, r)
        and c.get(r["idea"], "idea")["status"] == "active",
        "自主执行范围失效，需重新核对当前方向和版本",
        "SCOPE_DENIED",
    )
    return original


def branch_state(c, plan):
    rounds = {
        r["id"]: r
        for r in c.items("round", idea=plan["idea"])
        if r.get("branch") == plan["branch"]
    }
    tasks = [
        t
        for t in c.items("task", idea=plan["idea"])
        if t["round"] in rounds and t["status"] in ("failed", "succeeded")
    ]
    failures = []
    for t in reversed(tasks):
        if t["status"] != "failed" or (
            failures and t["failure"] != failures[0]["failure"]
        ):
            break
        failures.append(t)
    if len(failures) >= 4:
        return "相同类别故障已达首次加三次重试，暂停分支并排查"
    if plan.get("purpose") == "optimization":
        target = plan["target"]
        vals = [
            t["metrics"][target["metric"]]
            for t in tasks
            if t["status"] == "succeeded"
            and target["metric"] in t["metrics"]
            and all(
                rounds[t["round"]].get(k) == plan.get(k)
                for k in ("protocol", "target", "split", "dataset_blob", "purpose")
            )
        ]
        if len(vals) >= 6:
            best = max if target["op"] == ">=" else min
            if best(vals) == best(vals[:-5]):
                return "连续五轮无改善，暂停优化分支复盘"
    return ""


def schedule(hub, c, plan, a, number, parent):
    validate_plan(c, a, plan)
    digest = signature(plan)
    previous = c.items("round", autonomy_key=digest)
    if previous:
        return dict(previous[-1], reused=True)
    if plan["device"] == "gpu" and (not hub.gpu_profile or plan.get("hours",0) and plan["hours"]>8 or plan["timeout"]>GPU_SECONDS):
        from .validation_gpu import gpu_proposal

        return gpu_proposal(c, plan, digest, number, parent)
    blocked = branch_state(c, plan)
    if blocked:
        notice(c, plan["idea"], "branch." + plan["branch"], blocked)
        return dict(status="paused", reason=blocked, idea=plan["idea"])
    if c.items(
        "validation", idea=plan["idea"], category="branch_stop", branch=plan["branch"]
    ):
        return dict(status="paused", reason="技术分支已结束", idea=plan["idea"])
    if plan.get("retry_of"):
        require(
            not c.items("round", retry_of=plan["retry_of"]),
            "该失败已有恢复计划",
            "CONFLICT",
        )
    require(hub.cpu_isolated, "缺少 CPU 隔离能力，保持停止", "CAPABILITY_MISSING")
    r = c.create(
        "round",
        dict(
            **plan,
            status="authorized",
            signature=fingerprint(plan),
            autonomous=True,
            autonomy_key=digest,
            number=number,
            parent_round=parent,
            selected=list(range(1, len(plan["candidates"]) + 1)),
        ),
    )
    scope = c.create("validation_scope", dict(round=r["id"], plan=plan))
    r = c.update(r, scope_id=scope["id"])
    c.event(
        "round.autonomous",
        r["id"],
        idea=r["idea"],
        commit=r["commit"],
        stage=r["stage"],
    )
    budget_seconds = plan["seconds_budget"]
    if budget_seconds > 7200:
        budget(c, r["idea"], "cpu", budget_seconds, "候选累计预计秒数")
    tasks = hub.experiment_enqueue(
        c, dict(round=r["id"], revision=r["revision"], all=True)
    )
    return dict(r, task_ids=[t["id"] for t in tasks["tasks"]])


class Validation:
    def direction_request(self, c, a):
        require(enabled(c), "未启用方向决策")
        i = c.get(a["idea"], "idea", a["revision"])
        changes = a["changes"]
        require(
            i["status"] == "active"
            and isinstance(changes, dict)
            and changes
            and set(changes)
            <= {"direction", "goal", "constraints", "acceptance", "status"},
            "方向修改范围无效",
        )
        for key in changes:
            if key == "status":
                require(changes[key] == "archived", "方向只能申请终止")
            else:
                field(changes, key, 100 if key == "direction" else 4000)
        scope = dict(
            changes=changes, before={k: i[k] for k in changes}, why=field(a, "why", 600)
        )
        import time

        for d in c.items("decision", idea=i["id"], type="direction", status="pending"):
            if (
                d["details"] == scope
                and d["subject_rev"] == i["revision"]
                and d["expires"] > time.time()
            ):
                return d
        return self._decision(
            c,
            "direction",
            i["id"],
            "方向变更 · " + i["name"],
            scope,
            i["id"],
            i["revision"],
        )

    def validation_record(self, c, a):
        require(enabled(c), "未启用自主验证")
        i = c.get(a["idea"], "idea")
        require(i["status"] == "active", "方向未激活")
        kind = a["kind"]
        if kind == "budget":
            return budget(
                c, i["id"], a["resource"], a["amount"], field(a, "reason", 400)
            )
        require(
            kind
            in (
                "stage",
                "finding",
                "blocked",
                "delivery",
                "cost",
                "handoff",
                "branch_stop",
            ),
            "未知记录类型",
        )
        stage = field(a, "stage", 100)
        text = field(a, "text", 4000)
        extra = {}
        if kind == "cost":
            known = c.items(
                "validation", idea=i["id"], category="cost", source=a.get("source")
            )
            if known:
                return known[-1]
            from .meter import number

            extra = dict(
                model=field(a, "model", 120),
                amount=number(a["amount"], "费用"),
                unit=field(a, "unit", 20),
                source=field(a, "source", 200),
            )
        if kind in ("delivery", "handoff"):
            extra = dict(
                conclusion=field(a, "conclusion", 300),
                limits=field(a, "limits", 1200),
                reproduce=field(a, "reproduce", 2500),
                evidence=a.get("evidence", []),
            )
            require(
                isinstance(extra["evidence"], list)
                and all(c.get(x).get("idea") == i["id"] for x in extra["evidence"]),
                "证据不属于本方向",
            )
            require(
                extra["evidence"] or "不足" in extra["conclusion"],
                "无证据时只能交付证据不足",
            )
        if kind == "branch_stop":
            extra["branch"] = field(a, "branch", 100)
        row = c.create(
            "validation",
            dict(idea=i["id"], category=kind, stage=stage, text=text, **extra),
        )
        c.event("validation." + kind, row["id"], idea=i["id"], stage=stage)
        if kind != "cost":
            notice(c, i["id"], kind + "." + stage, text, record=row["id"])
        return row
