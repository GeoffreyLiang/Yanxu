"""准入纯函数。未知成本不会被默认为零。"""

from math import isfinite

LEVELS = ("main", "child", "grandchild")
AUXILIARY = ("manager", "memory", "review")
LEVEL_NAMES = {
    "main": "主 Agent",
    "child": "子 Agent",
    "grandchild": "孙 Agent",
    "manager": "科研总管",
    "memory": "记忆管理员",
    "review": "独立评审",
}


def defaults():
    return {
        "roles": {k: dict(model="", effort="", spawn=False, direct=0) for k in LEVELS + AUXILIARY},
        "descendants": 0,
        "cpu": 1,
        "competitive": False,
        "backfill": False,
        "max_gpu_hours": None,
        "max_memory_mib": None,
        "grace": 90,
    }


def valid_number(n, low, high, whole=False):
    return type(n) in ((int,) if whole else (int, float)) and low <= n <= high and isfinite(n)


def apply_policy(base, overrides, ceiling=None):
    if not isinstance(overrides, dict) or set(overrides) - set(defaults()):
        raise ValueError("参数名无效")
    combined = {**base, **overrides, "roles": {k: v.copy() for k, v in base["roles"].items()}}
    if not isinstance(overrides.get("roles", {}), dict):
        raise ValueError("角色列表无效")
    for role, fields in overrides.get("roles", {}).items():
        if (
            role not in combined["roles"]
            or not isinstance(fields, dict)
            or set(fields) - set(combined["roles"][role])
        ):
            raise ValueError("角色或参数无效")
        combined["roles"][role].update(fields)
    for role, f in combined["roles"].items():
        if any(
            not isinstance(f[key], str) or len(f[key]) > 120 or f[key].strip() != f[key]
            for key in ("model", "effort")
        ):
            raise ValueError("模型及思考强度应为单个值")
        if bool(f["model"]) != bool(f["effort"]):
            raise ValueError("模型和档位需要一起选择")
        if not valid_number(f["direct"], 0, 200, True) or type(f["spawn"]) is not bool:
            raise ValueError("直属上限需要 0 到 200 的整数")
        if role not in LEVELS[:2] and (f["spawn"] or f["direct"]):
            raise ValueError("该角色不允许派生")
    for k, lo, hi in [("cpu", 1, 8), ("descendants", 0, 200), ("grace", 10, 3600)]:
        if not valid_number(combined[k], lo, hi, True):
            raise ValueError(f"{k} 需要 {lo} 到 {hi} 的整数")
    for k in ["max_gpu_hours", "max_memory_mib"]:
        if combined[k] is not None and not valid_number(combined[k], 0.000001, 1e6):
            raise ValueError("GPU 阈值必须为空或正数")
    for k in ("competitive", "backfill"):
        if type(combined[k]) is not bool:
            raise ValueError("开关必须是布尔值")
    if ceiling:
        for role, limit in ceiling["roles"].items():
            v = combined["roles"][role]
            v["direct"] = min(v["direct"], limit["direct"])
            v["spawn"] = v["spawn"] and limit["spawn"]
        for k in ["cpu", "descendants", "grace", "max_gpu_hours", "max_memory_mib"]:
            if ceiling[k] is None or combined[k] is None:
                combined[k] = None
            else:
                combined[k] = min(combined[k], ceiling[k])
        for k in ("competitive", "backfill"):
            combined[k] &= ceiling[k]
    return combined


def agent_reason(policy, active, parent, available, role=None):
    """active 是同一根任务尚未释放的运行。准入与分配在同一写事务。"""
    level = 0 if not parent else parent["depth"] + 1
    if level > 2:
        return "孙级不可派生"
    if parent:
        if parent["role"] not in LEVELS[:2] or parent["status"] not in ("running", "waiting"):
            return "父运行不允许派生"
        limits = policy["roles"][parent["role"]]
        if not limits["spawn"]:
            return "父级派生开关已关闭"
        if sum(1 for r in active if r.get("parent") == parent["id"]) >= limits["direct"]:
            return "直属并发已满"
        if sum(1 for r in active if r["depth"] > 0) >= policy["descendants"]:
            return "子孙总并发已满"
    if role and role != LEVELS[level] and (level or role not in AUXILIARY):
        return "层级不匹配"
    target = policy["roles"][role or LEVELS[level]]
    if not target["model"] or target["effort"] not in available.get(target["model"], []):
        return "模型或档位不可用，禁止回退"
    return ""


def gpu_reason(job, free_mib, hours_left, policy, now):
    if not job.get("active") or not job.get("approved") or job.get("expires", 0) <= now:
        return "等待有效授权"
    if not job.get("ready"):
        return "输入不完整"
    mem, hours = job.get("memory_mib"), job.get("hours")
    if not all(valid_number(v, 0.000001, 1e7) for v in (mem, hours)) or not job.get("basis"):
        return "成本或依据未知，需人工核实"
    if not job.get("high_approved") and any(
        limit is None or val > limit
        for limit, val in ((policy["max_gpu_hours"], hours), (policy["max_memory_mib"], mem))
    ):
        return "等待高消耗审批"
    if hours > hours_left:
        return "剩余预算不足"
    if free_mib is None or mem > free_mib:
        return "可用显存不足或读数过期"
    if not policy["backfill"]:
        return "GPU 补位已关闭"
    return ""


def choose_gpu(queue, free_mib, hours_left, policy, now):
    for item in sorted(queue, key=lambda j: (-j.get("priority", 0), j["created"])):
        if not gpu_reason(item, free_mib, hours_left, policy, now):
            return item
    return None
