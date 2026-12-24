"""Idea 的测算额度。正式训练和性能测量各有独立账目。

真实设备只有受控监护进程可以结算。无需 CUDA 的演练使用单独账户。
"""

import math
import time
from decimal import Decimal

from .rules import fingerprint, require
from .storage import now

HOUR = 3600
DEFAULT_HOURS = 1


def hours_text(value):
    return f"{value:.6f}".rstrip("0").rstrip(".")


def number(value, name, minimum=0, maximum=10**9, integer=False):
    require(
        (type(value) is int or (not integer and type(value) is float))
        and minimum <= value <= maximum
        and math.isfinite(value),
        name + "超出有效范围",
    )
    return value


def as_seconds(hours, *, allow_zero=False, maximum=1_000_000):
    """额度按整 GPU 秒核算，截去不足一秒的尾数，不能超过批准的小时数。"""
    value = number(hours, "GPU 小时", 0, maximum)
    seconds = int(Decimal(str(value)) * HOUR)
    require(seconds > 0 or (allow_zero and value == 0), "非零额度至少需要 1/3600 GPU 小时")
    return seconds


def _union_seconds(intervals):
    """Round each continuous period of device use once, after merging overlaps."""
    seconds = 0
    start = end = None
    for left, right in sorted(intervals):
        if end is None or left > end:
            if end is not None:
                seconds += math.ceil(end - start)
            start = left
            end = right
        else:
            end = max(end, right)
    return seconds + (math.ceil(end - start) if end is not None else 0)


def gpu_usage(jobs, *, admission_at=None):
    """Return consumed and outstanding GPU seconds. Admission uses a common hard deadline."""
    spent = reserved = 0
    shared = {}
    for j in jobs:
        if j.get("extension"):
            continue
        start = j.get("clock_start")
        if not j.get("cohort") or start is None or j["simulated"]:
            # Historical, simulated, exclusive and not-yet-launched jobs.
            spent += j["charged"]
            reserved += j["reserved"]
            continue
        key = j["idea"], j["uuid"], j["cohort"]
        actual, projected = shared.setdefault(key, ([], []))
        end = start + j["elapsed"]
        if admission_at is not None and j["status"] == "running":
            # An overlapping task may reuse this reservation, but cannot extend
            # the common budget past admission_at + the remaining actual time.
            end = max(end, admission_at)
        if end > start:
            actual.append((start, end))
        if j["status"] != "closed" and admission_at is None:
            end = max(end, start + j.get("duration", j["seconds"]))
        projected.append((start, end))
    for actual, projected in shared.values():
        used = _union_seconds(actual)
        spent += used
        reserved += _union_seconds(projected) - used
    return spent, reserved


def _ledger(c, idea, simulated=False, *, admission_at=None):
    c.get(idea, "idea")
    records = c.items("probe", idea=idea, simulated=simulated)
    extra = sum(x["seconds"] for x in c.items("credit", idea=idea, simulated=simulated))
    limits = c.items("probe_limit", idea=idea, simulated=simulated)
    current = limits[-1] if limits else None
    base = current["total_seconds"] if current else DEFAULT_HOURS * HOUR
    # 调整的是总额。保留历史追加记录，只叠加上次设限之后新批准的额度。
    if current:
        extra -= current["prior_credits"]
    reserved = sum(x["reserved"] for x in records if x["status"] in ("reserved", "unknown"))
    spent = sum(x["charged"] for x in records if x["status"] == "closed")
    if getattr(c.store,"autonomous",False):
        jobs=c.items("gpu_job",idea=idea,simulated=simulated)
        gpu_spent, gpu_reserved = gpu_usage(jobs, admission_at=admission_at)
        spent += gpu_spent
        reserved += gpu_reserved
        base,extra=8*HOUR,0
    return {
        "base": base,
        "total": base + extra,
        "added": extra,
        "reserved": reserved,
        "used": spent,
        "remaining": max(0, base + extra - reserved - spent),
        "revision": len(limits),
    }


def account(c, idea, simulated=False, *, admission_at=None):
    ledger = _ledger(c, idea, simulated, admission_at=admission_at)
    revision = ledger.pop("revision")
    extensions=[x for x in c.items("gpu_job",idea=idea,simulated=simulated) if x.get("extension")]
    return {
        "idea": idea,
        "simulated": simulated,
        "unit": "GPU 小时",
        "revision": revision,
        "extension_used": sum(x["charged"] for x in extensions)/HOUR,
        "extension_reserved": sum(x["reserved"] for x in extensions)/HOUR,
        "default_hours": 8 if getattr(c.store,"autonomous",False) else DEFAULT_HOURS,
        **{key: value / HOUR for key, value in ledger.items()},
    }


def reserve(c, variant, cards, seconds, simulated=False):
    """调用者必须持有 Store.tx(True)。并发的方案和接班人共用同一份余额。"""
    v = c.get(variant, "variant")
    i = c.get(v["idea"], "idea")
    p = c.project()
    require(i["status"] == "active" and not p["stopped"] and not p["paused"], "项目或想法未激活")
    require(not simulated or p["fixture"], "只能在合成项目演练", "SCOPE_DENIED")
    cards = number(cards, "卡数", 1, 64, True)
    seconds = number(seconds, "测算时长", 1, 10**12, True)
    size = cards * seconds
    budget = _ledger(c, i["id"], simulated)
    require(
        size <= budget["remaining"],
        "测算额度不足，请缩短试跑或申请追加额度",
        "NEEDS_APPROVAL",
        remaining=budget["remaining"] / HOUR,
        unit="GPU 小时",
    )
    row = c.create(
        "probe",
        dict(
            idea=i["id"],
            variant=v["id"],
            commit=v["commit"],
            simulated=simulated,
            cards=cards,
            seconds=seconds,
            reserved=size,
            charged=0,
            status="reserved",
            deadline=time.time() + seconds,
            started=now(),
        ),
    )
    c.event("probe.reserved", row["id"], idea=i["id"], seconds=size, simulated=simulated)
    return row


def estimate(measurement):
    """按实际测到的训练步骤推算。初始化只加一次，评估和存盘按计划次数加。"""
    steps = number(measurement["steps"], "测量步数", 1, 10**8, True)
    total = number(measurement["steps_per_epoch"], "每轮步数", steps, 10**8, True)
    epochs = number(measurement["epochs"], "训练轮数", 1, 10**6, True)
    seconds = number(measurement["train_seconds"], "训练耗时", 0.000001)
    cards = number(measurement["cards"], "卡数", 1, 64, True)
    init = number(measurement.get("init_seconds", 0), "预热时长")
    evaluation = number(measurement.get("eval_seconds", 0), "评估耗时")
    saves = number(measurement.get("save_seconds", 0), "存盘耗时")
    checks = number(measurement.get("evaluations", epochs), "评估次数", 0, 10**6, True)
    writes = number(measurement.get("saves", 1), "存盘次数", 0, 10**6, True)
    peak = number(measurement["peak_mib"], "峰值显存", 1, 10**6, True)
    per = seconds / steps * total
    duration = init + per * epochs + evaluation * checks + saves * writes
    return dict(
        steps=steps,
        steps_per_epoch=total,
        epochs=epochs,
        cards=cards,
        epoch_seconds=round(per, 4),
        wall_seconds=math.ceil(duration),
        gpu_seconds=math.ceil(duration * cards),
        gpu_hours=math.ceil(duration * cards) / HOUR,
        peak_mib=peak,
        steps_per_second=round(steps / seconds, 4),
        partial=steps != total,
        reliable=steps == total or (steps >= 10 and steps * 20 >= total),
        basis="完整 Epoch" if steps == total else f"部分步数外推（{steps}/{total}）",
        overhead_seconds=round(init + checks * evaluation + writes * saves, 4),
        suggested_seconds=math.ceil(duration * 1.15),
    )


def settle(c, probe, elapsed, outcome, sample=None):
    row = c.get(probe, "probe")
    require(row["status"] in ("reserved", "unknown"), "测算已结算", "CONFLICT")
    if outcome == "unknown":
        c.event("probe.unknown", probe, reason="未查明进程状态，继续占用额度")
        return c.update(row, status="unknown")
    require(outcome in ("completed", "failed", "cancelled", "timeout"), "测算结束状态无效")
    # 超时或进程崩溃也收费，无法证明停止时不得释放预占。
    elapsed = number(elapsed, "监护计时")
    charge = math.ceil(elapsed * row["cards"])
    if charge > row["reserved"]:
        outcome, sample = "timeout", None
    result = None
    if sample is not None:
        require(outcome == "completed" and sample["cards"] == row["cards"], "测算设备不一致")
        result = estimate(sample)
        require(sample["train_seconds"] <= elapsed, "训练耗时超过监护时长")
    closed = c.update(
        row,
        status="closed",
        outcome=outcome,
        charged=charge,
        ended=now(),
        measurement=sample,
        estimate=result,
        overrun=max(0, charge - row["reserved"]),
    )
    seq = c.event(
        "probe.closed",
        probe,
        idea=row["idea"],
        charged=charge,
        outcome=outcome,
        simulated=row["simulated"],
    )
    c.summarize(
        row["idea"],
        ("演练 · " if row["simulated"] else "")
        + f"测算消耗 {hours_text(charge / HOUR)} GPU 小时，{outcome}",
        "probe",
        seq,
        source=probe,
    )
    return closed


def require_measurement(c, ref, variant):
    row = c.get(ref, "probe")
    require(
        row["variant"] == variant["id"]
        and row["commit"] == variant["commit"]
        and not row["simulated"]
        and row["status"] == "closed"
        and row["outcome"] == "completed"
        and (row.get("estimate") or {}).get("reliable"),
        "需要同版本的可信实测，模拟或过短测算不能用于真实训练",
        "NEEDS_APPROVAL",
    )
    return {
        "probe": ref,
        "estimate": row["estimate"],
        "basis_hash": fingerprint(row["measurement"]),
    }


class Meter:
    def request_probe_limit(self, c, params):
        c.require_human()
        idea = c.get(params["idea"], "idea")
        simulated = params.get("simulated", False)
        require(
            type(simulated) is bool and (not simulated or c.project()["fixture"]), "账户类型无效"
        )
        if getattr(c.store,"autonomous",False):
            from .autonomy import budget
            return budget(c,idea["id"],"gpu",params["hours"],"调整验证预估量，不修改累计上限")
        before = account(c, idea["id"], simulated)
        require(
            params.get("before") == before, "额度或用量已变，请刷新后重新设置", "STALE_REVISION"
        )
        target = as_seconds(params.get("hours"), allow_zero=True)
        ledger = _ledger(c, idea["id"], simulated)
        require(target >= ledger["used"] + ledger["reserved"], "总额度不能低于已用与预占之和")
        require(target != ledger["total"], "新额度与当前额度相同")
        scope = dict(idea=idea["id"], simulated=simulated, before=before, hours=target / HOUR)
        for d in c.items("decision", status="pending", type="probe_limit", idea=idea["id"]):
            if (
                d["details"] == scope
                and d["subject_rev"] == idea["revision"]
                and d["expires"] > time.time()
            ):
                return d
        return self._decision(
            c, "probe_limit", idea["id"], "调整测算总额度", scope, idea["id"], idea["revision"]
        )

    def approve_probe_limit(self, c, d):
        scope = d["details"]
        idea = c.get(d["idea"], "idea", d["subject_rev"])
        sim = scope["simulated"]
        require(
            scope["before"] == account(c, idea["id"], sim),
            "测算余额已变，请重新核对",
            "STALE_REVISION",
        )
        credits = sum(x["seconds"] for x in c.items("credit", idea=idea["id"], simulated=sim))
        c.create(
            "probe_limit",
            dict(
                idea=idea["id"],
                simulated=sim,
                decision=d["id"],
                total_seconds=round(scope["hours"] * HOUR),
                prior_credits=credits,
            ),
        )
        c.event("probe.limit_changed", idea["id"], hours=scope["hours"], simulated=sim)

    def probe_status(self, c, a):
        simulated = a.get("simulated") is True
        return account(c, a["idea"], simulated)

    def probe_estimate(self, c, a):
        return {**estimate(a), "source": "手工估算，仅供预览", "can_authorize": False}

    def probe_demo(self, c, a):
        c.require_human()
        v = c.get(a["variant"], "variant", a["revision"])
        m = a["sample"]
        estimate(m)
        duration = math.ceil(m["train_seconds"] + m.get("init_seconds", 0))
        item = reserve(c, v["id"], m["cards"], duration, True)
        return settle(c, item["id"], duration, "completed", m)

    def probe_request(self, c, a):
        v = c.get(a["variant"], "variant", a["revision"])
        require(
            self.gpu_enforced and self.probe_adapter is not None,
            "未通过 GPU 隔离与强制停机验收，真实试跑已关闭",
            "CAPABILITY_MISSING",
        )
        row = reserve(c, v["id"], a["cards"], a["seconds"])
        # 仅登记任务。由执行器在提交后核对版本、截止时间和单 Epoch 上限再启动。
        return self.probe_adapter.register(c, row, v, a)

    def probe_extend(self, c, a):
        idea = c.get(a["idea"], "idea")
        require(("hours" in a) != ("seconds" in a), "请按 GPU 小时指定追加额度")
        seconds = (
            as_seconds(a["hours"], maximum=24)
            if "hours" in a
            else number(a["seconds"], "追加额度", 1, 86400, True)
        )
        simulated = a.get("simulated") is True
        require(not simulated or c.project()["fixture"], "仅限合成项目")
        reason = a.get("reason", "")
        require(isinstance(reason, str) and 1 <= len(reason.strip()) <= 800, "请说明追加原因")
        if getattr(c.store,"autonomous",False):
            from .autonomy import budget
            rows=c.items("allocation",idea=idea["id"],resource="gpu")
            return budget(c,idea["id"],"gpu",(rows[-1]["amount"] if rows else 2)+seconds/HOUR,reason)
        scope = dict(
            idea=idea["id"],
            hours=seconds / HOUR,
            simulated=simulated,
            before=account(c, idea["id"], simulated),
            reason=reason,
        )
        return self._decision(
            c, "credit", idea["id"], "追加测算额度", scope, idea["id"], idea["revision"]
        )
