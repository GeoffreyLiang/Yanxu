"""R06. 持久化的模拟监护器，使用显式时间和释放回执，没有物理设备入口。"""

import math
from statistics import mean, pstdev
from .rules import require, fingerprint
from .autonomy import GPU_SECONDS, notice
from .meter import number, as_seconds, HOUR, account


def gpu_proposal(c, plan, digest, number_, parent):
    hours = number(
        plan.get("hours") or plan["seconds_budget"] / HOUR, "预计 GPU 小时", 0.000001
    )
    external = hours > account(c, plan["idea"])["remaining"]
    state = "handoff" if external else "blocked"
    reason = (
        "超出本机剩余额度，建议缩小验证或留给外机"
        if external
        else "真实 GPU 未准入，缺少隔离、连续计量、停训及释放核验"
    )
    r = c.create(
        "round",
        dict(
            **plan,
            status=state,
            autonomy_key=digest,
            number=number_,
            parent_round=parent,
            autonomous=True,
            signature=fingerprint(plan),
            reason=reason,
        ),
    )
    if external:
        handoff(c, r, reason)
    notice(c, plan["idea"], "gpu." + state, reason, round=r["id"], hours=hours)
    return r


def handoff(c, r, reason):
    return c.create(
        "validation",
        dict(
            category="handoff",
            idea=r["idea"],
            stage=r.get("stage", "本机验证"),
            text=reason,
            conclusion="本机验证边界",
            limits="仅生成本地说明，未传输或启动外机",
            reproduce={
                k: r.get(k)
                for k in (
                    "commit",
                    "environment",
                    "command",
                    "dataset",
                    "input_refs",
                    "weights",
                    "seed",
                    "protocol",
                    "split",
                    "candidates",
                    "checkpoint",
                    "hours",
                    "stop_rule",
                )
            },
            evidence=[r["id"]],
        ),
    )


def enqueue(
    c,
    idea,
    seconds,
    kind="inference",
    devices=(0,),
    *,
    stamp,
    protocol="",
    window=3,
    delta=0.001,
    source=None,
    checkpoint=None,
    metric="score",
    higher=True,
):
    require(
        c.project()["fixture"] and c.store.autonomous,
        "模拟器仅用于独立样例",
        "SCOPE_DENIED",
    )
    require(c.get(idea, "idea")["status"] == "active", "方向未激活")
    require(kind in ("training", "finetune", "inference", "evaluation"), "不支持的类型")
    require(
        devices
        and len(set(devices)) == len(devices)
        and all(type(i) is int and i >= 0 for i in devices),
        "设备不明确",
    )
    number(seconds, "预计用时", 1, 10**8, True)
    number(window, "窗口", 2, 100, True)
    number(delta, "最小改善", 0)
    key = fingerprint([idea, stamp])
    old = c.items("gpu_job", request_key=key)
    if old:
        return old[0]
    if source:
        d = c.get(source, "decision")
        require(
            d["type"] == "continuation"
            and d["status"] == "approved"
            and d["idea"] == idea
            and d["details"]["seconds"] == seconds * len(devices)
            and checkpoint == d["details"]["checkpoint"]
            and not c.items("gpu_job", extension=source),
            "续训任务不匹配",
            "SCOPE_DENIED",
        )
    state = "queued" if source or seconds * len(devices) <= GPU_SECONDS else "handoff"
    row = c.create(
        "gpu_job",
        dict(
            idea=idea,
            request_key=key,
            seconds=seconds,
            kind_name=kind,
            devices=list(devices),
            protocol=protocol,
            window=window,
            delta=delta,
            metric=metric,
            higher=higher,
            status=state,
            simulated=True,
            charged=0,
            reserved=0,
            checkpoint=checkpoint,
            extension=source,
            save_seconds=min(60, seconds // 10),
        ),
    )
    if state == "handoff":
        handoff(c, row, "长时训练转外机准备")
    return row


def jobs(db):
    return [
        (pid, key)
        for pid, key in db.execute(
            "SELECT project,id FROM objects WHERE kind='gpu_job' ORDER BY rowid"
        )
    ]


def dispatch(hub, db, at):
    # 需由调用者持有单一写事务。没有释放确认的设备永远不重新分配。
    blocked = set()
    last = {}
    queue = []
    for pid, key in jobs(db):
        c = hub.sysctx(db, pid)
        r = c.get(key)
        if r["status"] in ("running", "releasing", "unknown"):
            blocked.update(r["devices"])
        if r.get("released") is not None:
            for device in r["devices"]:
                if last.get(device, (-1, None))[0] < r["released"]:
                    last[device] = (r["released"], r["idea"])
        if (
            r["status"] != "queued"
            or c.project()["paused"]
            or c.project()["stopped"]
            or c.get(r["idea"])["status"] != "active"
        ):
            continue
        queue.append((c, r))
    queue.sort(
        key=lambda item: any(
            last.get(k, (0, None))[1] == item[1]["idea"] for k in item[1]["devices"]
        )
    )
    started = []
    for c, r in queue:
        if blocked.intersection(r["devices"]):
            continue
        n = len(r["devices"])
        remaining = round(account(c, r["idea"], True)["remaining"] * HOUR)
        if not r["extension"] and r["seconds"] * n > remaining:
            if account(c, r["idea"], True)["reserved"] == 0:
                c.update(r, status="handoff", reason="剩余额度不足")
                handoff(c, r, "请缩小验证任务或转外机")
            continue
        blocked.update(r["devices"])
        started.append(
            c.update(
                r,
                status="running",
                start=at,
                deadline=at + r["seconds"],
                save_at=at + r["seconds"] - r["save_seconds"],
                reserved=n * r["seconds"],
            )
        )
        c.event("gpu.sim_started", r["id"], idea=r["idea"], devices=r["devices"])
    return started


def advance(c, key, at, *, end=None, released=False, checkpoint=None):
    r = c.get(key, "gpu_job")
    if r.get("released") is not None:
        return r
    require(
        r["status"] in ("running", "releasing", "unknown") and r["simulated"],
        "模拟任务不在运行",
    )
    elapsed = min(r["seconds"], max(0, at - r["start"]))
    used = max(r["charged"], math.ceil(elapsed * len(r["devices"])))
    cause = r.get("outcome") or ("limit" if at >= r["deadline"] else end)
    if c.project()["paused"] or c.project()["stopped"]:
        cause = "cancelled"
    require(not released or cause, "尚未结束不能释放")
    before = account(c, r["idea"], True)
    row = c.update(
        r,
        charged=used,
        checkpoint=checkpoint or r.get("checkpoint"),
        save_due=at >= r["save_at"],
        reserved=0 if released else r["seconds"] * len(r["devices"]) - used,
        outcome=cause,
        released=at if released else None,
        status="closed"
        if released
        else ("unknown" if cause == "unknown" else "releasing" if cause else "running"),
    )
    if before["used"] < 6.4 <= account(c, r["idea"], True)["used"]:
        notice(c, r["idea"], "gpu.80", "本机 GPU 验证已使用 80%")
    if released:
        c.event("gpu.sim_released", key, idea=r["idea"], charged=used, outcome=cause)
    return row


def assess(
    hub,
    c,
    key,
    history,
    *,
    answered=False,
    extra=1,
    gap="",
    benefit="",
    stop="",
    split="validation",
):
    job = c.get(key, "gpu_job")
    idea = job["idea"]
    all_jobs=c.items("gpu_job",idea=idea,simulated=job["simulated"])
    usage=account(c,idea,job["simulated"])

    def close(reason):
        return notice(c, idea, "gpu.result", reason, job=key)

    if (
        job["status"] != "closed"
        or usage["used"] < 8
        or any(x["status"] in ("running", "unknown", "releasing") for x in all_jobs)
    ):
        return close("等待停训及设备释放核验")
    if answered:
        return close("核心问题已回答，交付现有证据")
    if (
        job["extension"]
        or not job.get("checkpoint")
        or job["kind_name"] not in ("training", "finetune")
    ):
        return close("汇总现有结果，不再续训")
    if split != "validation" or not job["protocol"]:
        return close("缺少独立验证协议")
    w = job["window"]
    if len(history) < w * 3:
        return close("验证样本不足")
    if not all(
        isinstance(x, dict)
        and x.get("protocol") == job["protocol"]
        and x.get("split") == "validation"
        and x.get("checkpoint")
        and all(
            type(x.get(k)) in (int, float) and math.isfinite(x[k])
            for k in ("train", "val", job["metric"])
        )
        for x in history
    ):
        return close("数据缺失、非有限或协议不一致")
    if len({x["checkpoint"] for x in history}) != len(history):
        return close("检查点重复")
    windows = [history[-3 * w :][j * w : (j + 1) * w] for j in range(3)]

    def series(k):
        return [mean(x[k] for x in group) for group in windows]

    train, val, score = map(series, ("train", "val", job["metric"]))
    best = min(history, key=lambda x: x["val"])
    evidence = fingerprint([idea, job["protocol"], history])
    existing = c.items("decision", type="continuation", idea=idea)
    if any(
        d["details"]["evidence"] == evidence
        or d["subject"] == key
        or d["status"] == "pending"
        for d in existing
    ):
        return close("此证据已处理或已有待审")
    noise = max(pstdev(x["val"] for x in group) for group in windows)
    if not all(
        train[i + 1] <= train[i] + job["delta"]
        and val[i] - val[i + 1] > max(noise, job["delta"])
        and (score[i + 1] - score[i]) * (1 if job["higher"] else -1) > 0
        for i in range(2)
    ):
        return close(
            "过拟合、平台期或关键指标证据不足，保留最佳检查点 " + best["checkpoint"]
        )
    if not job["simulated"] and best["checkpoint"]!=job["checkpoint"]:
        return close("最佳验证结果与保存的检查点不一致")
    if not gap or not benefit or not stop or not best["checkpoint"]:
        return close("缺少决定性证据、预计收益或停止条件")
    if extra >= 8 or extra > job["seconds"] * len(job["devices"]) / HOUR:
        handoff(c, job, "仍需长时间训练")
        return close("生成外机交接")
    seconds = as_seconds(extra)
    require(seconds % len(job["devices"]) == 0, "追加量须能按卡均分")
    details = dict(
        usage=usage,simulated=job["simulated"],
        seconds=seconds,
        hours=extra,
        evidence=evidence,
        checkpoint=best["checkpoint"],
        train=train,
        val=val,
        score=score,
        protocol=job["protocol"],
        best=best["val"],
        gap=gap,
        benefit=benefit,
        stop=stop,
        charges=[(x["id"], x["kind_name"], x["charged"]) for x in all_jobs],
        waiting=[
            x["idea"] for x in c.items("gpu_job", status="queued") if x["idea"] != idea
        ],
    )
    return hub._decision(
        c,
        "continuation",
        key,
        "有限续训 · " + str(extra) + " GPU 小时",
        details,
        idea,
        job["revision"],
    )


def resume(c, d, external=False):
    c.require_human()
    job = c.get(d["subject"], "gpu_job", d["subject_rev"])
    if external:
        return handoff(c, job, "研究者选择外机复现")
    require(job["status"] == "closed" and not job["extension"], "原任务尚未释放")
    if not job["simulated"]:
        from .gpu_live import continue_task
        return continue_task(c,d,job)
    return enqueue(
        c,
        job["idea"],
        d["details"]["seconds"] // len(job["devices"]),
        job["kind_name"],
        job["devices"],
        stamp=d["id"],
        source=d["id"],
        checkpoint=d["details"]["checkpoint"],
        protocol=job["protocol"],
        window=job["window"],
        delta=job["delta"],
        metric=job["metric"],
        higher=job["higher"],
    )
