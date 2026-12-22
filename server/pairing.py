"""由操作者比对短码并批准。等待和一次性取回仅存在进程内。"""

import re
import secrets
import threading
import time

from .rules import require
from .storage import secure_hash, uid


class Pairing:
    def __init__(self):
        self.pending = {}
        self.lock = threading.Lock()

    def _prune(self):
        self.pending = {k: v for k, v in self.pending.items() if v["expires"] > time.time()}

    def begin(self, thread, proof, action):
        require(
            isinstance(thread, str) and re.fullmatch("[A-Za-z0-9_.:-]{4,140}", thread),
            "需要对应会话的编号",
        )
        require(isinstance(proof, str) and re.fullmatch("[a-f0-9]{64}", proof), "请求挑战无效")
        require(isinstance(action, str) and re.fullmatch("[a-z.]{2,64}", action), "操作名称无效")
        with self.lock:
            self._prune()
            require(len(self.pending) < 8, "连接申请过多，请先处理已有申请", "QUOTA_BUSY")
            key = uid("pair")
            view = dict(
                id=key,
                thread=thread,
                action=action,
                code=secrets.token_hex(4).upper(),
                expires=time.time() + 180,
            )
            self.pending[key] = {**view, "proof": proof, "state": "pending"}
            return view

    def views(self):
        with self.lock:
            self._prune()
            return [
                {k: v[k] for k in ("id", "thread", "code", "expires", "action")}
                for v in self.pending.values()
                if v["state"] == "pending"
            ]

    def status(self, key, secret):
        with self.lock:
            self._prune()
            item = self.pending.get(key)
            require(
                item and secrets.compare_digest(item["proof"], secure_hash(secret)),
                "连接申请无效或已过期",
                "AUTH_REQUIRED",
            )
            if item["state"] == "pending":
                return {"state": "pending"}
            self.pending.pop(key)
            return {
                k: item[k]
                for k in ("state", "project", "idea", "variant", "access_once", "expires")
                if k in item
            }

    def answer(self, hub, user, body):
        require(user["role"] == "human", "需要本机研究者操作", "SCOPE_DENIED")
        with self.lock:
            self._prune()
            item = self.pending.get(body["id"])
            require(
                item and item["code"] == body["code"] and item["state"] == "pending",
                "连接申请已改变",
                "STALE_REVISION",
            )
            if body.get("reject"):
                item.update(state="denied")
                return {"state": "denied"}
            require(body.get("confirmed") is True, "请先核对两端短码", "NEEDS_APPROVAL")
            args = {
                "role": "agent",
                "minutes": body["minutes"],
                "actions": body["actions"],
                "thread": item["thread"],
                "idea": body.get("idea"),
                "variant": body.get("variant"),
            }
            require(
                item["action"] in args["actions"] or item["action"] == "session",
                "申请动作未在授权列表中",
            )
            result = hub.command(
                user,
                {
                    "project": body["project"],
                    "args": args,
                    "action": "grant.issue",
                    "request_id": body["request_id"],
                },
            )
            require(result.get("access_once"), "这次授权已领取，请重新连接", "STALE_REVISION")
            item.update(
                state="allowed",
                project=body["project"],
                idea=args["idea"],
                variant=args["variant"],
                access_once=result["access_once"],
            )
            return {"state": "allowed", "actor": result["actor"], "expires": result["expires"]}
