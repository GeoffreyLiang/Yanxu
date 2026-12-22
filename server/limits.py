"""执行适配器的事务准入。未经验证的模型与 GPU 不走此入口。"""

import secrets
import time

from . import pool
from .capacity import gpu_reason, valid_number
from .rules import ACTIVE, require
from .storage import now, secure_hash

ADMISSION_DDL = """
CREATE TABLE IF NOT EXISTS gpu_slots(
    device TEXT PRIMARY KEY,project TEXT NOT NULL REFERENCES projects(id),task TEXT NOT NULL,budget_id TEXT NOT NULL,
    expires REAL NOT NULL, amount REAL NOT NULL, token_hash TEXT NOT NULL,state TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS gpu_costs(
    project TEXT NOT NULL REFERENCES projects(id),budget_id TEXT NOT NULL,
    budget REAL NOT NULL,spent REAL NOT NULL DEFAULT 0,reserved REAL NOT NULL DEFAULT 0,
    PRIMARY KEY(project,budget_id)
);
"""


def reserve_gpu(c, device, job, policy, free_mib, budget_id, budget, enabled=False):
    require(enabled, "设备执行入口未验收", "CAPABILITY_MISSING")
    require(c.db.in_transaction, "申请设备前必须持有写事务")
    require(valid_number(budget, 0.00001, 1e6), "GPU 预算未知", "NEEDS_APPROVAL")
    require(
        not c.one("SELECT device FROM gpu_slots WHERE device=?", (device,)),
        "同一设备已有占用或待核实作业",
        "QUOTA_BUSY",
    )
    c.db.execute(
        "INSERT OR IGNORE INTO gpu_costs(project,budget_id,budget) VALUES(?,?,?)",
        (c.pid, budget_id, budget),
    )
    cost = c.one("SELECT * FROM gpu_costs WHERE project=? AND budget_id=?", (c.pid, budget_id))
    require(cost["budget"] == budget, "不得扩大预算", "SCOPE_DENIED")
    reason = gpu_reason(
        job, free_mib, cost["budget"] - cost["spent"] - cost["reserved"], policy, time.time()
    )
    require(not reason, reason, "NEEDS_APPROVAL")
    lease = secrets.token_urlsafe(30)
    n = c.db.execute(
        "UPDATE gpu_costs SET reserved=reserved+? WHERE project=? AND budget_id=? AND reserved+spent+?<=budget",
        (job["hours"], c.pid, budget_id, job["hours"]),
    ).rowcount
    require(n, "预算已被占用", "QUOTA_BUSY")
    c.db.execute(
        "INSERT INTO gpu_slots VALUES(?,?,?,?,?,?,?,?)",
        (
            device,
            c.pid,
            job["id"],
            budget_id,
            job["expires"],
            job["hours"],
            secure_hash(lease),
            "reserved",
        ),
    )
    c.event("gpu.reserved", job["id"], device=device, hours=job["hours"])
    return lease


def settle_gpu(c, device, budget_id, lease, confirmed, actual=None):
    row = c.one(
        "SELECT * FROM gpu_slots WHERE project=? AND device=? AND token_hash=?",
        (c.pid, device, secure_hash(lease)),
    )
    require(row, "租约已失效或与设备不匹配", "SCOPE_DENIED")
    require(row["budget_id"] == budget_id, "不能跨预算结算", "SCOPE_DENIED")
    if not confirmed or not valid_number(actual, 0, 1e8):
        c.db.execute("UPDATE gpu_slots SET state='unknown' WHERE device=?", (device,))
        c.event("gpu.unknown", row["task"], device=device)
        return "unknown"
    c.db.execute(
        "UPDATE gpu_costs SET spent=spent+?,reserved=reserved-? WHERE project=? AND budget_id=?",
        (actual, row["amount"], c.pid, budget_id),
    )
    c.db.execute("DELETE FROM gpu_slots WHERE device=?", (device,))
    c.event("gpu.settled", row["task"], device=device, hours=actual)
    return "closed"


class ControlledRoles:
    """可供受控执行器调用的登记层，不托管外部桌面进程。"""

    def __init__(self, models):
        self.models = models

    def reserve(self, c, task, parent, depth, role, desired, policy_revision):
        access = secrets.token_urlsafe(32)
        r = c.create(
            "run",
            dict(
                idea=task["idea"],
                task=task["id"],
                variant=task["variant"],
                parent=parent["id"] if parent else None,
                depth=depth,
                role=role,
                status="leased",
                policy_revision=policy_revision,
                model=desired["model"],
                effort=desired["effort"],
                workspace=c.get(task["variant"], "variant")["path"],
                heartbeat=time.time(),
                expires=time.time() + 60,
                lease=secure_hash(access),
                api=None,
            ),
        )
        c.event(
            "agent.leased",
            r["id"],
            task=task["id"],
            depth=depth,
            role=role,
            policy_revision=policy_revision,
        )
        return {"id": r["id"], "lease": access}

    def verify(self, c, key, token):
        r = c.get(key, "run")
        require(
            r["lease"] == secure_hash(token)
            and r["expires"] > time.time()
            and r["status"] in ("leased", "running", "waiting"),
            "过期执行器不得回写",
            "SCOPE_DENIED",
        )
        return r

    def request(self, c, key, token, policy):
        r = self.verify(c, key, token)
        desired = policy["roles"][r["role"]]
        require(
            desired["effort"] in self.models.get(desired["model"], []),
            "新模型或档位不可用",
            "CAPABILITY_MISSING",
        )
        if r["api"]:
            require(r["status"] == "waiting", "当前已有在途请求", "QUOTA_BUSY")
            slot = pool.poll(c.db, key, r["api"])
        else:
            slot = pool.take(c.db, key, c.pid, key)
        require(slot["state"] in ("active", "queued"), "上游流状态待核实", "OUTCOME_UNKNOWN")
        c.update(
            r,
            api=slot["ref"],
            status="running" if slot["state"] == "active" else "waiting",
            heartbeat=time.time(),
            expires=time.time() + 60,
            model=desired["model"],
            effort=desired["effort"],
        )
        return slot

    def finish_request(self, c, key, token, actual, confirmed):
        r = self.verify(c, key, token)
        require(r["api"], "没有在途请求")
        state = pool.end(c.db, key, r["api"], confirmed)["state"]
        match = actual.get("model") == r["model"] and actual.get("effort") == r["effort"]
        status = "unknown" if state == "unknown" else "waiting" if match else "failed"
        c.event(
            "agent.request_end",
            key,
            actual=actual,
            status=status,
            reason="" if match else "实际模型或档位与指定值不一致",
        )
        return c.update(
            r, status=status, api=r["api"] if status == "unknown" else None, actual=actual
        )

    def close(self, c, key, token, result):
        r = self.verify(c, key, token)
        require(not r["api"], "需先确认请求结束", "OUTCOME_UNKNOWN")
        require(
            not any(x["status"] in ACTIVE + ("waiting",) for x in c.items("run", parent=key)),
            "子执行仍未回收",
            "QUOTA_BUSY",
        )
        c.event("agent.closed", key, result=result)
        return c.update(r, status="succeeded", result=result, finished=now())
