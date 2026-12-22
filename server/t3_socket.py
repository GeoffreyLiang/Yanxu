"""每个 MCP 进程持有一个短期随机凭证，向 Agent 仅显示核对码。"""

import contextlib
import json
import os
import re
import socketserver
import threading

from .rules import Problem, require, serial
from .safety import scrub
from .storage import Context, secure_hash, uid
from .t3_bridge import Offline

MAIN = {
    "reconstruction.prepare",
    "reconstruction.review",
    "idea.request_activation",
    "idea.propose",
    "variant.create",
    "variant.diff",
    "variant.save",
    "variant.promote",
    "context.get",
    "memory.add",
    "round.list",
    "round.propose",
    "question.ask",
    "handoff",
    "probe.status",
    "probe.estimate",
    "probe.request",
    "probe.extend",
    "experiment.enqueue",
    "task.status",
    "log.get",
    "session.mail",
    "trace.search",
    "inherited",
    "project.summary",
}
MANAGER = {"project.digest", "project.summary", "manager.propose", "question.ask", "idea.propose"}
SCOPED = {
    "reconstruction.prepare",
    "reconstruction.review",
    "idea.request_activation",
    "context.get",
    "inherited",
    "session.mail",
    "handoff",
    "memory.add",
    "question.ask",
    "variant.create",
    "probe.status",
    "probe.extend",
}
EXPOSE = {"summary", "attach", "research", "choices"}


def view(c, b, hub):
    if b["role"] == "manager":
        return {"manager": True, "project": hub.project_digest(c, {}), "url": hub.t3.url}
    i = c.get(b["idea"], "idea")
    selected = {}
    for key, fields in {
        "reconstruction": "id series model dataset split version number revision status count bytes removed reason path",
        "variant": "id name revision status commit",
        "task": "id name status metrics seconds reason config commit",
        "round": "id name status candidates selected device revision seconds_budget timeout commit",
        "decision": "id title status type selected",
        "memory": "id category text",
    }.items():
        selected[key] = [
            {k: r.get(k) for k in fields.split()} for r in c.items(key, idea=i["id"])[-15:]
        ]
    return dict(
        idea={k: i[k] for k in ("id", "name", "goal", "revision", "status", "conclusion")},
        budget=hub.probe_status(c, {"idea": i["id"]}),
        project=c.project()["name"],
        url=hub.t3.url,
        **selected,
    )


def execute(hub, req):
    operation = req["op"]
    require(operation in EXPOSE, "未知接口")
    key = req["key"]
    require(isinstance(key, str) and re.fullmatch("[a-f0-9]{64}", key), "会话证明无效")
    digest = secure_hash(key)
    a = req.get("args", {})
    if operation == "attach":
        thread = a["thread"]
        require(
            re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_:-]{5,159}", thread), "请填写正确的 T3 会话 ID"
        )
        target = hub.t3.cli("thread", "show", thread)["thread"]
        require(
            target["threadId"] == thread
            and not target["archived"]
            and not target.get("parentThreadId"),
            "请使用目标主会话",
            "SCOPE_DENIED",
        )
        with hub.store.tx(True) as db:
            c = Context(
                hub.store,
                db,
                a["project"],
                {"role": "unbound", "actor": "connection_" + digest[:10], "transport": "t3-mcp"},
                uid("connect"),
            )
            c.project()
            current = c.one(
                "SELECT id FROM objects WHERE kind='binding' AND json_extract(data,'$.active')=1 "
                "AND json_extract(data,'$.session_key')=?",
                (digest,),
            )
            require(not current, "此 MCP 进程已关联，请先解绑", "CONFLICT")
            code = digest[:8].upper()
            d = hub.link_request(
                c,
                {
                    "thread": thread,
                    "label": "核对码 " + code,
                    "idea": a.get("idea"),
                    "role": a.get("role", "agent"),
                    "session_key": digest,
                },
            )
            return dict(
                decision=d["id"],
                code=code,
                url=hub.t3.url,
                message="等待研究者在 T3 Needs you 核对会话 ID 和核对码。",
            )
    with hub.store.tx() as db:
        row = db.execute(
            "SELECT project,id FROM objects WHERE kind='binding' AND "
            "json_extract(data,'$.active')=1 AND json_extract(data,'$.mode')='t3' "
            "AND json_extract(data,'$.session_key')=?",
            (digest,),
        ).fetchone()
        if not row:
            return dict(
                unbound=True,
                url=hub.t3.url,
                message="从研序看板复制项目和 Idea 编号，在本会话调用 yanxu_attach 申请关联。",
            )
        c = hub.sysctx(db, row["project"])
        b = c.get(row["id"], "binding")
        role = b["role"]
        auth = dict(
            transport="t3-mcp",
            actor="mcp_" + b["id"],
            binding=b["id"],
            thread=b["thread"],
            project=c.pid,
            idea=b["idea"],
            role=role,
            session_key=digest,
            actions=sorted(MAIN if role == "agent" else MANAGER),
        )
        c.auth = auth
        if operation == "summary":
            return {**scrub(view(c, b, hub)), "url": hub.t3.url}
    if operation == "choices":
        require(role == "agent", "总管不能创建实验", "SCOPE_DENIED")
        action = "round.propose"
        with hub.store.tx() as db:
            c = Context(hub.store, db, row["project"], auth, uid("choices"))
            source = c.get(a["round"], "round", a["revision"])
            require(source["idea"] == b["idea"] and source.get("candidates"), "不存在可选的方案")
            v = c.get(source["variant"], "variant")
            require(source["commit"] == v["commit"], "代码已更新，需重新拟定方案", "STALE_REVISION")
            choices = a["selected"]
            require(
                isinstance(choices, list)
                and choices
                and all(type(n) is int and 1 <= n <= len(source["candidates"]) for n in choices),
                "候选不在清单",
            )
            changes = dict(
                source,
                revision=v["revision"],
                parent_round=source["id"],
                candidates=[source["candidates"][n - 1] for n in choices],
                name="重选 · " + source["name"][:104],
            )
            changes["assets"] = [x["id"] for x in source["assets"]]
            if "configs" in a:
                overrides = a["configs"]
                require(
                    isinstance(overrides, list)
                    and len(overrides) == len(choices)
                    and len(set(choices)) == len(choices),
                    "数量与勾选项不符",
                )
                space = {k: [] for k in source["space"]}
                for old, cfg in zip(changes["candidates"], overrides):
                    require(
                        isinstance(cfg, dict) and set(cfg) == set(old),
                        "参数名已改变，请重新拟定方案",
                    )
                    for k, value in cfg.items():
                        require(
                            (type(value) in (int, float) and type(old[k]) in (int, float))
                            or (type(old[k]) is str and type(value) is str),
                            "参数类型不匹配",
                        )
                        if value not in space[k]:
                            space[k].append(value)
                changes.update(candidates=overrides, space=space)
            changes.pop("retry_of", None)
            if a.get("timeout") is not None:
                changes["timeout"] = a["timeout"]
            if a.get("seconds_budget") is not None:
                changes["seconds_budget"] = a["seconds_budget"]
            args = changes
    else:
        action = a["action"]
        args = a.get("params", {})
        require(
            action in auth["actions"] and isinstance(args, dict),
            "操作不在本会话权限内",
            "SCOPE_DENIED",
        )
        if b["idea"] and action in SCOPED:
            require(args.get("idea", b["idea"]) == b["idea"], "仅限本 Idea", "SCOPE_DENIED")
            args["idea"] = b["idea"]
        if b["role"] == "manager" and action == "question.ask":
            require(
                not args.get("idea") and not args.get("task"),
                "总管仅可提出项目级问题",
                "SCOPE_DENIED",
            )
    rid = a.get("request_id") or uid("mcp")
    result = hub.command(
        auth, dict(action=action, args=args, request_id=rid, project=row["project"])
    )
    return {"action": action, "request_id": rid, "data": scrub(result), "url": hub.t3.url}


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(12)
        try:
            req = json.loads(self.rfile.readline(1 << 20))
            result = {"data": execute(self.server.hub, req)}
        except Problem as exc:
            result = {"error": exc.message, "code": exc.code}
        except Offline:
            result = {"error": "无法核验目标 T3 会话，请确认 ID 及环境"}
        except (ValueError, KeyError, IndexError, TypeError, OSError, AttributeError):
            result = {"error": "请求格式无效或服务不可用"}
        self.wfile.write((serial(result) + "\n").encode())


@contextlib.contextmanager
def gateway(hub):
    path = hub.store.root / "state" / "research.sock"
    if path.is_socket():
        path.unlink()
    with socketserver.ThreadingUnixStreamServer(str(path), Handler) as ipc:
        ipc.daemon_threads = True
        os.chmod(path, 0o600)
        ipc.hub = hub
        worker = threading.Thread(target=ipc.serve_forever, daemon=True)
        worker.start()
        try:
            yield
        finally:
            ipc.shutdown()
            worker.join(3)
            if path.is_socket():
                path.unlink()
