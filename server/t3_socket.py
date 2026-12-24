"""每个 MCP 进程持有一个短期随机凭证，向 Agent 仅显示核对码。"""

import contextlib
import json
import os
import re
import socketserver
import threading
import time

from .rules import Problem, require, serial
from .safety import scrub
from .storage import Context, secure_hash, uid
from .t3_bridge import Offline
from . import local_imports

MAIN = {
    "direction.request",
    "validation.record",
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
    "local_preview",
    "local_import",
    "local_read",
}
MANAGER = {
    "project.digest",
    "project.summary",
    "manager.propose",
    "question.ask",
    "idea.propose",
    "local_preview",
    "local_import",
    "local_read",
}
SCOPED = {
    "direction.request",
    "validation.record",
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
EXPOSE = {"summary", "review_card", "attach", "research", "choices", "workspace"}
LOCAL_READ = {"local_preview", "local_read"}
LOCAL_WRITE = {"local_import"}


def new_reviews(c, b):
    # 同一审批单在总管、主会话和换绑后的会话中只展示一次。展示不等于批准。
    return c.db.execute(
        "SELECT o.id, json_extract(o.data,'$.title') AS title, "
        "json_extract(o.data,'$.subject') AS subject FROM objects o "
        "WHERE o.project=? AND o.kind='decision' AND json_extract(o.data,'$.status')='pending' "
        "AND json_extract(o.data,'$.expires')>? "
        "AND (?='manager' OR json_extract(o.data,'$.idea')=?) "
        "AND NOT EXISTS (SELECT 1 FROM events e WHERE e.project=o.project "
        "AND e.target=o.id AND e.topic='t3.card_issued') ORDER BY o.rowid",
        (c.pid, time.time(), b["role"], b["idea"]),
    ).fetchall()


def review_hint(c, b):
    return {"show_review_card": True} if new_reviews(c, b) else {}


def view(c, b, hub):
    imports = local_imports.summary(c, b.get("idea"))
    gpu_info={"available":bool(hub.gpu_profile),"device":hub.gpu_profile["name"] if hub.gpu_profile else None,
              "sharing":hub.gpu_sharing if hub.gpu_profile else None,
              "reason":"" if hub.gpu_profile else hub.gpu_reason,"runtime":"Python 3.10 / PyTorch 2.8 CUDA 12.9" if hub.gpu_profile else None}
    if getattr(hub.t3,"native",False):
        if gpu_info["available"]:
            gpu_info["runtime"]="Windows / PyTorch CUDA"
    if b["role"] == "manager":
        return {
            "local_imports": imports,
            "manager": True,"gpu_execution":gpu_info,
            "project": hub.project_digest(c, {}),
            "url": hub.t3.url,
        }
    i = c.get(b["idea"], "idea")
    selected = {}
    for key, fields in {
        "reconstruction": "id series model dataset split version number revision status count bytes removed reason path",
        "variant": "id name revision status commit",
        "task": "id name status metrics seconds reason config commit",
        "round": "id name status candidates selected device purpose memory_mib revision seconds_budget timeout commit",
        "decision": "id title status type selected",
        "memory": "id category text",
    }.items():
        selected[key] = [
            {k: r.get(k) for k in fields.split()} for r in c.items(key, idea=i["id"])[-15:]
        ]
    return dict(
        idea={k: i[k] for k in ("id", "name", "goal", "revision", "status", "conclusion")},
        budget=hub.probe_status(c, {"idea": i["id"]}),
        gpu_execution=gpu_info,
        gpu_jobs=[{k:j.get(k) for k in ("task","kind_name","mode","memory_mib","status","charged","reserved","start","deadline","outcome","checkpoint","extension")} for j in c.items("gpu_job",idea=i["id"],simulated=False)[-10:]],
        project=c.project()["name"],
        local_imports=imports,
        url=hub.t3.url,
        **selected,
    )


def windows_access(hub):
    if os.name=="nt" and getattr(hub.t3,"native",False):
        from pathlib import Path
        return {"windows_read":{"drives":[drive[0] for drive in os.listdrives() if Path(drive).is_dir()],
                "instructions":"原生 Windows。可直接搜索和读取科研资料。运行实验请通过 round.propose 提交，原件禁止改写。"}}
    if not getattr(hub.t3, "presets", None) or hub.t3.provider:
        return {}
    drives = [letter.upper() for letter in "abcdefghijklmnopqrstuvwxyz"
              if os.path.ismount("/mnt/" + letter)]
    return {"windows_read": {
        "drives": drives,
        "instructions": "可直接通过 shell 或 Python 只读搜索和读取本机 Windows 各盘文件。"
                        "可用 wslpath -u 转换路径。local_imports 只列已登记资料，"
                        "为空也可以按交接路径直接查找原件。普通读取无需导入，实验按当前策略调度。",
    }}


def execute(hub, req):
    operation = req["op"]
    require(operation in EXPOSE | LOCAL_READ | LOCAL_WRITE, "未知接口")
    key = req["key"]
    require(isinstance(key, str) and re.fullmatch("[a-f0-9]{64}", key), "会话证明无效")
    digest = secure_hash(key)
    a = req.get("args", {})
    if operation == "attach":
        thread = a["thread"]
        require(
            re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_:-]{5,159}", thread),
            "请填写正确的 T3 会话 ID",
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
                {
                    "role": "unbound",
                    "actor": "connection_" + digest[:10],
                    "transport": "t3-mcp",
                },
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
    with hub.store.tx(operation == "review_card") as db:
        row = db.execute(
            "SELECT project,id FROM objects WHERE kind='binding' AND "
            "json_extract(data,'$.active')=1 AND json_extract(data,'$.mode')='t3' "
            "AND json_extract(data,'$.session_key')=?",
            (digest,),
        ).fetchone()
        if not row:
            return dict(
                **windows_access(hub),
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
        if operation == "review_card":
            fresh = new_reviews(c, b)
            if not fresh:
                return {"silent": True}
            card = view(c, b, hub)
            card["autonomous"]=getattr(c.store,"autonomous",False)
            card["reviews"] = [dict(r) for r in fresh]
            for r in fresh:
                c.event("t3.card_issued", r["id"], binding=b["id"])
            return {**scrub(card), "url": hub.t3.url}
        if operation == "summary":
            desktop_info={}
            if getattr(hub.t3,"native",False):
                from .win_workspace import describe
                desktop_info["workspace"]=describe(c,b,hub.t3)
            return {"cpu_execution":{"runtime":hub.cpu_runtime.name if hub.cpu_runtime else "system",
                    "policy":"host_load" if getattr(c.store,"autonomous",False) else "legacy",
                    "logical_cpus":os.cpu_count() if os.name=="nt" else len(os.sched_getaffinity(0)),
                    "output_file_gib":10 if getattr(c.store,"autonomous",False) else None},
                    **scrub(view(c, b, hub)), **desktop_info, **windows_access(hub), **review_hint(c, b), "autonomous":getattr(c.store,"autonomous",False),
                    "url": hub.t3.url}
    if operation=="workspace":
        from .win_workspace import draft
        return draft(hub,auth,a)
    if operation in LOCAL_READ | LOCAL_WRITE:
        require(
            operation in auth["actions"],
            "本地文件工具不在当前会话权限内",
            "SCOPE_DENIED",
        )
        result = local_imports.execute(hub, auth, operation, a)
        if operation == "local_import" and result.get("status") == "pending":
            with hub.store.tx() as db:
                result.update(review_hint(hub.sysctx(db, row["project"]), b))
        return result
    if operation == "choices":
        require(role == "agent", "总管不能创建实验", "SCOPE_DENIED")
        action = "round.propose"
        with hub.store.tx() as db:
            c = Context(hub.store, db, row["project"], auth, uid("choices"))
            source = c.get(a["round"], "round", a["revision"])
            require(
                source["idea"] == b["idea"] and source.get("candidates"),
                "不存在可选的方案",
            )
            v = c.get(source["variant"], "variant")
            require(
                source["commit"] == v["commit"],
                "代码已更新，需重新拟定方案",
                "STALE_REVISION",
            )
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
    with hub.store.tx() as db:
        hint = review_hint(hub.sysctx(db, row["project"]), b)
    return {
        **hint,
        "action": action,
        "request_id": rid,
        "data": scrub(result),
        "url": hub.t3.url,
    }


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
