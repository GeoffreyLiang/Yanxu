"""A per-Idea editable draft and a version-checked path back to the research repository."""

import json

from .gitstore import ident, sha
from .rules import require
from .safety import contained, preview, read_regular, relative_file
from .storage import uid


def home(t3, project, idea):
    base = t3.workspace / ident(project) / (ident(idea) if idea else "manager")
    require(
        base.resolve() == base and base.is_relative_to(t3.workspace),
        "科研工作区路径已改变",
        "SCOPE_DENIED",
    )
    return base


def describe(c, b, t3):
    base = home(t3, c.pid, b["idea"])
    return dict(
        directory=str(base),
        history=str(base / "历史对话.md") if (base / "历史对话.md").is_file() else None,
        allowed="当前 Idea 的代码、文档、分析与输出"
        if b["idea"]
        else "科研总管的进度、建议和报告",
        platform="Windows",
        tool="yanxu_workspace" if b["idea"] else None,
    )


def draft(hub, auth, a):
    require(
        auth["role"] == "agent"
        and auth.get("idea")
        and getattr(hub.t3, "native", False),
        "仅 Windows Idea 主会话可操作自己的方案",
        "SCOPE_DENIED",
    )
    op = a.get("operation")
    require(op in ("checkout", "diff", "commit"), "未知工作区操作")
    with hub.store.tx() as db:
        c = hub.sysctx(db, auth["project"])
        b = c.get(auth["binding"], "binding")
        require(
            b["active"]
            and b["session_key"] == auth["session_key"]
            and b["idea"] == auth["idea"],
            "关联已失效",
        )
        v = c.get(a["variant"], "variant")
        require(
            v["idea"] == auth["idea"]
            and c.get(v["idea"], "idea")["status"] == "active",
            "只能处理当前已激活 Idea",
            "SCOPE_DENIED",
        )
        base = home(hub.t3, c.pid, v["idea"])
        key = ident(v["id"])
        tag = sha(v["commit"])
        directory = base / "drafts" / key / tag
        require(
            directory.resolve() == directory and base.is_dir(),
            "草稿目录异常",
            "SCOPE_DENIED",
        )
        receipt = hub.store.root / "state" / "drafts" / key / (tag + ".json")
        if op == "checkout" and not directory.exists():
            hub.store.space(64 << 20)
            c.repo.export(tag, directory)
            receipt.parent.mkdir(exist_ok=True, parents=True)
            with receipt.open("x", encoding="utf8") as f:
                json.dump(preview(directory)["files"], f)
        require(
            directory.is_dir() and receipt.is_file(),
            "先 checkout 当前版本，旧草稿会保留",
            "STALE_REVISION",
        )
        result = dict(
            variant=key, commit=tag, revision=v["revision"], directory=str(directory)
        )
        if op == "checkout":
            return result
        require(
            a.get("commit") == tag,
            "提交已变化，先 checkout 新版，旧草稿会保留",
            "STALE_REVISION",
        )
        old = {x["path"]: x for x in json.loads(receipt.read_text(encoding="utf8"))}
        now = preview(directory)
        current = {x["path"]: x for x in now["files"]}
        changed = [
            x
            for x, m in current.items()
            if x not in old or old[x]["sha256"] != m["sha256"]
        ]
        missing = sorted(set(old) - set(current))
        result.update(changed=changed, missing=missing, excluded=now["excluded"][:25])
        if op == "diff":
            return result
        # Never infer deletion from a partial copy, hidden file or a failed editor write.
        deleted = a.get("remove", [])
        require(
            isinstance(deleted, list)
            and all(relative_file(p) == p and p in missing for p in deleted),
            "只能移除明确列出的方案源码",
        )
        require(not (set(missing) - set(deleted)), "有未确认的源码缺失，请先核对 diff")
        changes = {
            x: read_regular(contained(directory, x)).decode("utf8") for x in changed
        }
        changes.update({x: None for x in deleted})
        if not changes:
            return dict(result, reused=True)
    saved = hub.command(
        auth,
        dict(
            project=auth["project"],
            action="variant.save",
            request_id=uid("draft"),
            args=dict(
                id=key, revision=v["revision"], changes=changes, reason=a.get("reason")
            ),
        ),
    )
    return dict(result, saved=saved)
