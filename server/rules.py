"""只测试合成对象的关系、审批和实验边界。"""

import hashlib
import json
import math
from collections import defaultdict

TAKE = (
    "code",
    "idea",
    "theory",
    "experiment",
    "failures",
    "references",
    "summary",
    "weights",
    "environment",
)
CONCLUSIONS = ("尚未验证", "初步有效", "部分有效", "已验证有效", "当前证据不支持", "结论不确定")
STATES = ("draft", "pending", "active", "shelved", "archived")
TERMINAL = ("succeeded", "failed", "cancelled")
ACTIVE = ("leased", "running", "unknown")


def serial(data):
    return json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def fingerprint(data):
    return hashlib.sha256(serial(data).encode()).hexdigest()


class Problem(Exception):
    def __init__(self, code, message, **extra):
        self.code = code
        self.message = message
        self.extra = extra
        super().__init__(message)


def require(test, message, code="INVALID", **more):
    if not test:
        raise Problem(code, message, **more)


def acyclic(own, child, parents, edges):
    """全程不递归，支持任意深度。批准前由事务再次调用。"""
    require(child in own and set(parents) <= own, "来源不属于此项目", "SCOPE_DENIED")
    require(len(set(parents)) == len(parents), "同一来源只能选择一次")
    ancestors = defaultdict(set)
    for edge in edges:
        ancestors[edge["child"]].add(edge["parent"])
    visited = set()
    walk = list(parents)
    while walk:
        node = walk.pop()
        require(node != child, "形成循环，无法继承", "CYCLE")
        if node in visited:
            continue
        visited.add(node)
        walk.extend(ancestors[node])


def selected(parents, items):
    require(isinstance(items, list) and len(items) == len(parents), "请逐项确认来源和范围")
    choices = {p["idea"]: p["snapshot"] for p in parents}
    seen = set()
    primary = []
    for entry in items:
        idea = entry["idea"]
        require(
            idea in choices and entry.get("snapshot") == choices[idea],
            "父节点或快照已更换，请重新申请",
            "STALE_REVISION",
        )
        take = entry.get("take")
        require(
            isinstance(take, list)
            and take
            and set(take) <= set(TAKE)
            and len(take) == len(set(take)),
            "请选择有效继承项",
        )
        require(idea not in seen, "重复来源")
        if entry.get("primary"):
            require("code" in take, "主起点必须选中代码")
            primary.append(idea)
        seen.add(idea)
    has_code = any("code" in t["take"] for t in items)
    require(len(primary) == int(has_code), "请选定唯一代码起点")
    return items


def summarize(tasks, decisions):
    counts = defaultdict(int)
    for task in tasks:
        s = task["status"]
        if s in ("succeeded", "cancelled"):
            continue
        if s == "failed" and any(t.get("previous") == task["id"] for t in tasks):
            continue
        counts[
            {
                "queued": "等待资源",
                "running": task.get("phase", "实验"),
                "failed": "异常",
                "waiting": "等待人工决策",
                "leased": "准备中",
                "unknown": "待核实",
            }.get(s, s)
        ] += 1
    for d in decisions:
        if d["status"] == "pending" and not any(
            t.get("decision") == d["id"] and t["status"] == "waiting" for t in tasks
        ):
            counts["等待人工决策"] += 1
    return dict(counts) or {"空闲": 1}


def attempt_allowed(plan, attempts, config, previous=None):
    require(plan["status"] in ("approved","authorized"), "本轮没有有效授权", "NEEDS_APPROVAL")
    require(
        set(config) == set(plan["space"])
        and all(
            any(type(config[k]) is type(x) and config[k] == x for x in xs)
            for k, xs in plan["space"].items()
        ),
        "配置超出本轮批准的搜索空间",
        "NEEDS_APPROVAL",
    )
    require(not any(a.get("goal_hit") for a in attempts), "已达停止条件", "STOPPED")
    used = [a for a in attempts if not a.get("previous")]
    matches = [a for a in attempts if a.get("config") == config]
    if previous:
        require(matches and matches[-1]["id"] == previous, "不允许从过时记录重试", "STALE_REVISION")
        failure = matches[-1]
        require(
            failure["status"] == "failed" and failure.get("failure") in ("crash", "environment"),
            "仅程序或环境故障允许重试",
            "NEEDS_APPROVAL",
        )
        require(
            len([a for a in attempts if a.get("previous")]) < plan["retries"],
            "已用完重试额度",
            "NEEDS_APPROVAL",
        )
        if failure.get("error_id"):
            require(
                sum(1 for a in matches if a.get("error_id") == failure["error_id"]) < 2,
                "相同错误重复出现，需人工判断",
                "NEEDS_APPROVAL",
            )
    else:
        require(not matches, "重复配置需核对已有尝试", "NEEDS_APPROVAL")
        require(len(used) < plan["max_count"], "达到批准的组合数", "NEEDS_APPROVAL")
    reserved = sum(
        a.get("seconds", plan["timeout"]) if a["status"] in TERMINAL else plan["timeout"]
        for a in attempts
    )
    require(
        reserved + plan["timeout"] <= plan["seconds_budget"], "总时长预算不足", "NEEDS_APPROVAL"
    )
    return plan["seconds_budget"] - reserved - plan["timeout"]


def hit_target(plan, metrics):
    target = plan.get("target")
    if not target:
        return False
    value = metrics.get(target["metric"])
    if type(value) not in (int, float) or not math.isfinite(value):
        return False
    return value <= target["value"] if target["op"] == "<=" else value >= target["value"]
