"""项目资产、外部引用和最小交接。"""

from .gitstore import sha
from .ideas import field
from .rules import Problem, require, summarize
from .safety import contained, digest_file, reason, relative_file, scrub
from .storage import now

ASSET_TYPES = (
    "algorithm",
    "code",
    "split",
    "weights",
    "environment",
    "parameters",
    "evaluation",
    "plot",
    "data",
    "other",
)
ASSET_STATES = ("unverified", "runnable", "verified", "stable", "deprecated")


class Library:
    def asset_register(self, c, a):
        c.require_human()
        kind = a["type"]
        require(kind in ASSET_TYPES, "资产类型不受支持")
        name = field(a, "name", 140)
        loc = relative_file(a["location"])
        idea = a.get("idea") or None
        if idea:
            c.get(idea, "idea")
        previous = [x for x in c.items("asset", name=name) if x["type"] == kind]
        prior = previous[-1] if previous else None
        require(
            not prior or a.get("previous") == prior["id"],
            "已有新版本，请确认此版本的上一个来源",
            "STALE_REVISION",
        )
        origin = a.get("variant") or None
        if origin:
            variant = c.get(origin, "variant")
            require(not idea or idea == variant["idea"], "来源想法不匹配")
            idea = variant["idea"]
            commit = variant["commit"]
            require(
                commit == a.get("commit") and loc in c.repo.paths(commit), "代码位置或版本已变化"
            )
            digest = c.repo.paths(commit)[loc][1]
            size = len(c.repo.read(commit, loc))
        else:
            commit = None
            p = contained(c.repo.root / "assets", loc)
            require(p.is_file() and p.stat().st_nlink == 1, "项目资产必须为独立文件")
            size = p.stat().st_size
            require(reason(loc, 0) not in ("私有配置或凭据", "非法路径"), "拒绝登记私有配置")
            digest = digest_file(p)
        obj = c.create(
            "asset",
            dict(
                name=name,
                type=kind,
                idea=idea,
                location=loc,
                status="unverified",
                variant=origin,
                commit=commit,
                digest=digest,
                size=size,
                version=len(previous) + 1,
                previous=prior["id"] if prior else None,
                environment=field(a, "environment", 1000, True),
                description=field(a, "description", 1500, True),
            ),
        )
        c.event("asset.created", obj["id"], asset_type=kind, version=obj["version"], digest=digest)
        return obj

    def asset_valid(self, c, x):
        try:
            if x["commit"]:
                return c.repo.paths(x["commit"])[x["location"]][1] == x["digest"]
            return digest_file(contained(c.repo.root / "assets", x["location"])) == x["digest"]
        except (ValueError, KeyError, Problem, OSError):
            return False

    def asset_check(self, c, a):
        x = c.get(a["id"], "asset")
        used = [
            {"kind": "round", "id": r["id"], "name": r["name"]}
            for r in c.items("round")
            if any(f["id"] == x["id"] for f in r["assets"])
        ]
        used.extend(
            {"kind": "work", "id": w["id"], "name": w["name"]}
            for w in c.items("work")
            if x["commit"]
            and any(
                it["commit"] == x["commit"] and x["location"] in it["files"]
                for it in w["plan"]["items"]
            )
        )
        used.extend(
            {"kind": "idea", "id": e["child"], "name": c.get(e["child"])["name"]}
            for e in c.edges()
            if any(x["id"] in xs for xs in e["selected"].values())
        )
        return {"id": x["id"], "intact": self.asset_valid(c, x), "used_by": used, "checked": now()}

    def asset_status(self, c, a):
        c.require_human()
        x = c.get(a["id"], "asset", a["revision"])
        require(a["status"] in ASSET_STATES, "未知验证状态")
        proof = a.get("evidence")
        if a["status"] not in ("unverified", "deprecated"):
            evidence = c.get(proof)
            require(
                evidence["kind"] in ("task", "work")
                and evidence["status"] in ("succeeded", "runnable")
                and self.asset_valid(c, x),
                "需要有效运行证据",
            )
            require(
                (x["commit"] and x["commit"] == evidence.get("commit"))
                or (
                    evidence["kind"] == "task"
                    and any(z["id"] == x["id"] for z in evidence["assets"])
                )
                or evidence["id"] in [r["id"] for r in self.asset_check(c, a)["used_by"]],
                "证据未覆盖该资产",
            )
        c.event("asset.status", x["id"], status=a["status"], evidence=proof)
        return c.update(x, status=a["status"], evidence=proof)

    def knowledge_search(self, c, a):
        c.require_human()
        return {
            "items": self.knowledge.search(
                field(a, "q", 200), a.get("path", "01_Global"), a.get("page", 1)
            )
        }

    def knowledge_read(self, c, a):
        c.require_human()
        source = a["source"]
        line = a.get("line", 1)
        require(type(line) is int and 1 <= line <= 1000000, "超出片段范围")
        return self.knowledge.excerpt(source, line)

    def reference_add(self, c, a):
        c.require_human()
        idea = c.get(a["idea"], "idea")
        part = self.knowledge_read(c, a)
        require(a["checksum"] == part["checksum"], "来源版本已改变，请重新检查", "STALE_REVISION")
        saved = c.create(
            "reference",
            dict(
                idea=idea["id"],
                source=part["file_path"],
                title=part["title"],
                permalink=part["permalink"],
                checksum=part["checksum"],
                start=part["start_line"],
                end=part["end_line"],
                checked=now(),
                note=field(a, "note", 700, True),
            ),
        )
        c.event("reference.added", saved["id"], source=part["permalink"], version=part["checksum"])
        return saved

    def reference_read(self, c, a):
        c.require_human()
        ref = c.get(a["id"], "reference")
        try:
            excerpt = self.knowledge.excerpt(ref["source"], ref["start"])
            return {
                "reference": ref,
                "excerpt": excerpt,
                "state": "一致" if excerpt["checksum"] == ref["checksum"] else "来源已更新",
            }
        except Exception:
            return {"reference": ref, "state": "不可用 · 引用未刷新"}

    def variant_diff(self, c, a):
        v = c.get(a["id"], "variant")
        commit = sha(a.get("commit") or v["commit"])
        versions = [v["base"], v["commit"]] + [
            x["commit"] for x in c.items("checkpoint", variant=v["id"]) if x.get("commit")
        ]
        require(commit in versions, "版本不属于当前方案", "SCOPE_DENIED")
        base = c.project()["base"]
        changed = c.repo.changed(base, commit)
        result = {
            "id": v["id"],
            "idea": v["idea"],
            "revision": v["revision"],
            "head": v["commit"],
            "base": v["base"],
            "files": changed,
            "all": list(c.repo.paths(commit)),
            "commit": commit,
            "versions": list(dict.fromkeys(versions)),
        }
        if a.get("file"):
            name = relative_file(a["file"])
            require(name in result["all"], "该文件不在提交中")
            txt = c.repo.read(commit, name).decode("utf8")
            offset = a.get("offset", 0)
            require(type(offset) is int and offset >= 0, "游标无效")
            fragment = txt[offset : offset + 16000]
            result.update(
                content=fragment,
                next=offset + len(fragment),
                remaining=max(0, len(txt) - offset - len(fragment)),
            )
        return result

    def project_summary(self, c, a):
        p = c.project()
        ideas = c.items("idea")
        tasks = c.items("task")
        decisions = c.items("decision")
        return {
            "id": c.pid,
            "name": p["name"],
            "goal": p["goal"],
            "recent": [
                dict(text=m["text"], category=m["category"])
                for m in c.items("memory", idea=None)[-3:]
            ],
            "paused": p["paused"],
            "stopped": p["stopped"],
            "execution": summarize(tasks, decisions),
            "ideas": len(ideas),
            "active": sum(i["status"] == "active" for i in ideas),
            "works": len(c.items("work", status="runnable")),
            "pending": len([d for d in decisions if d["status"] == "pending"]),
            "cutoff": c.cutoff(),
        }

    def inherited(self, c, a):
        o = c.get(a["idea"], "idea")
        output = []
        for edge in c.edges():
            if edge["child"] != o["id"]:
                continue
            parts = {}
            for category, values in edge["selected"].items():
                if category in ("code", "idea", "theory"):
                    parts[category] = values
                    continue
                refs = []
                for key in values:
                    src = c.get(key)
                    require(src.get("idea") == edge["parent"], "继承来源不符", "SCOPE_DENIED")
                    view = {
                        k: src[k]
                        for k in (
                            "id",
                            "text",
                            "category",
                            "status",
                            "name",
                            "source",
                            "commit",
                            "protocol",
                            "reason",
                            "metrics",
                            "title",
                            "checksum",
                            "version",
                            "location",
                            "environment",
                            "digest",
                            "note",
                        )
                        if k in src
                    }
                    if src["kind"] == "memory":
                        view["evidence"] = []
                        for k in src.get("sources", [])[:8]:
                            evidence = c.get(k)
                            if (
                                evidence["kind"] == "evidence"
                                and evidence.get("idea") == edge["parent"]
                            ):
                                view["evidence"].append(evidence)
                    refs.append(view)
                parts[category] = refs
            output.append(
                {
                    "parent": edge["parent"],
                    "decision": edge["decision"],
                    "snapshot": edge["snapshot"],
                    "included": parts,
                }
            )
        return scrub({"items": output})

    def handoff(self, c, a):
        i = c.get(a["idea"], "idea")
        package = {
            "project": self.project_summary(c, {}),
            "project_memory": c.items("memory", idea=None)[-8:],
            "running": [
                t["id"]
                for t in c.items("task", idea=i["id"])
                if t["status"] not in ("succeeded", "failed", "cancelled")
            ],
            "approved": [
                dict(
                    id=r["id"],
                    commit=r["commit"],
                    selected=r.get("selected", []),
                    budget=r["seconds_budget"],
                    stop=r["stop_rule"],
                )
                for r in c.items("round", idea=i["id"], status="approved")
            ],
            "idea": i["id"],
            "name": i["name"],
            "paragraphs": i["paragraphs"],
            "guidance": i["guidance"],
            "constraints": i["constraints"],
            "goal": i["goal"],
            "acceptance": i["acceptance"],
            "conclusion": i["conclusion"],
            "inheritance": self.inherited(c, a)["items"],
            "workspace": [
                {"id": v["id"], "name": v["name"], "path": v["path"], "commit": v["commit"]}
                for v in c.items("variant", idea=i["id"])
            ],
            "records": [
                {
                    k: t.get(k)
                    for k in (
                        "id",
                        "round",
                        "commit",
                        "environment",
                        "path",
                        "status",
                        "reason",
                        "metrics",
                        "log",
                        "pre",
                        "post",
                    )
                }
                for t in c.items("task", idea=i["id"])
            ],
            "decisions": [
                {k: d.get(k) for k in ("id", "title", "type", "status", "note")}
                for d in c.items("decision", idea=i["id"])
            ],
            "references": c.items("reference", idea=i["id"]),
            "memory": c.items("memory", idea=i["id"])[-10:],
            "cutoff": c.cutoff(),
            "next": "先核对运行状态和授权，再逐项处理审批。不要重复启动。",
        }
        return scrub(package)
