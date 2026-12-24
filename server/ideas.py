"""研究起点、继承、方向、方案、版本与人工决策。"""

import time

from .gitstore import scan_source
from .rules import (
    CONCLUSIONS,
    STATES,
    acyclic,
    fingerprint,
    require,
    selected,
    serial,
)
from .safety import contained, secret_rx
from .storage import now, uid


def field(obj, key, limit=4000, optional=False):
    value = obj.get(key, "")
    require(
        isinstance(value, str) and len(value) <= limit and (optional or value.strip()),
        "请填写有效的 " + key + "，最多 " + str(limit) + " 字",
    )
    require(not secret_rx.search(value), "检测到疑似凭据，请只登记运行期引用", "UNSAFE_FILE")
    return value


def fragments(args):
    texts = args.get("paragraphs", [])
    require(
        isinstance(texts, list)
        and 0 < len(texts) <= 40
        and all(
            isinstance(s, str) and s.strip() and len(s) <= 10000 and not secret_rx.search(s)
            for s in texts
        ),
        "需要原文段落，每段最多 10000 字且不含凭据",
    )
    return [{"text": s, "at": now()} for s in texts]


class Ideas:
    def source_folder(self, name):
        require(isinstance(name, str) and len(name) < 250 and name, "需要导入目录")
        if name == "@fixture":
            return self.resources / "fixtures" / "original", self.resources / "fixtures"
        root = self.store.root / "imports"
        require(not name.startswith(("import_", ".copy-")), "会话快照不能作为其他项目的原版", "SCOPE_DENIED")
        source = contained(root, name)
        require(source.is_dir() and source.parent == root, "请选中 imports 下的独立子目录")
        return source, root

    def import_preview(self, c, a):
        c.require_human()
        src, allowed = self.source_folder(a["source"])
        m = scan_source(src, allowed, min(64 << 20, c.store.space()["remaining"] // 4))
        return {"source": a["source"], "manifest": m, "signature": fingerprint(m)}

    def project_create(self, c, a):
        c.require_human()
        name, goal = field(a, "name", 100), field(a, "goal")
        paper = field(a, "paper", 500, True)
        source = a.get("source", "")
        require(not a.get("missing"), "请先补齐必要输入再导入", "MISSING_INPUT")
        manifest = None
        src = None
        if source:
            check = self.import_preview(c, a)
            require(
                a.get("confirmed") is True and a.get("signature") == check["signature"],
                "需要核对最新纳入和排除清单",
                "STALE_REVISION",
            )
            manifest = check["manifest"]
            src, _ = self.source_folder(source)
        c.store.space(3 * (manifest or {}).get("size", 0) + (2 << 20))
        repo = c.repo
        repo.create()
        base = repo.initial(src, manifest)
        project = c.create_project(
            name,
            goal,
            dict(
                paper=paper,
                source=source,
                fixture=source == "@fixture",
                original=base if source else None,
                base=base,
                manifest=manifest,
                paused=False,
                stopped=False,
                reproduction=("skipped" if a.get("skip") else "not_started") if source else "none",
            ),
        )
        c.event(
            "project.created",
            c.pid,
            name=name,
            base=base,
            has_original=bool(src),
            manifest_hash=fingerprint(manifest) if manifest else None,
        )
        c.checkpoint(
            "change", base, reason="唯一原版 O" if src else "无原版的初始提交", status="unverified"
        )
        return project

    def project_origin(self, c, a):
        c.require_human()
        p = c.project()
        c.repo.verify_original(p.get("manifest"))
        manifest = p.get("manifest") or {"files": [], "excluded": [], "size": 0}
        return {
            "source": p.get("source") or "无原版",
            "commit": p["original"],
            "base": p["base"],
            "checksum": fingerprint(manifest) if p["original"] else None,
            "manifest": manifest,
            "reproduction": p["reproduction"],
            "verified_at": now() if p["original"] else None,
        }

    def reproduction_set(self, c, a):
        c.require_human()
        p = c.project()
        c.check(p, a["revision"])
        require(p["original"], "无原版可复现")
        require(p["reproduction"] not in ("running", "completed"), "已有进行中或已完成的复现")
        if a["status"] == "skipped":
            result = c.save_project({"reproduction": "skipped"}, p["revision"])
            c.event("reproduction.skipped", c.pid)
            return result
        require(a["status"] == "prepare", "无效操作")
        x = self.idea_propose(
            c,
            dict(
                name="原版复现",
                direction="复现",
                goal="按原版协议运行并核对差异",
                paragraphs=["使用原版 O 的独立工作区，适配仅保留在复现分支。"],
            ),
        )
        v = self._variant(c, x, "复现分支", p["original"], reproduction=True)
        return c.save_project(
            {"reproduction": "prepared", "reproduction_variant": v["id"]}, p["revision"]
        )

    def _decision(self, c, typ, subject, title, details, idea=None, revision=None, seconds=86400):
        decision = c.create(
            "decision",
            dict(
                type=typ,
                subject=subject,
                title=title,
                details=details,
                idea=idea,
                subject_rev=revision,
                status="pending",
                expires=time.time() + seconds,
                proposer=c.actor,
                signature=fingerprint(details),
            ),
        )
        c.event("decision.opened", decision["id"], type=typ, title=title, idea=idea)
        from .reviews import delivery

        delivery(c, decision)
        if self.phone and self.phone.enabled and not getattr(self.t3,"native",False):
            delivery(c, decision, kind="phone_delivery")
        return decision

    def _snap(self, c, item):
        parent = c.get(item["idea"], "idea")
        require(parent["status"] != "pending", "来源尚未获批")
        variant = c.get(item["variant"], "variant") if item.get("variant") else None
        if variant:
            require(variant["idea"] == parent["id"], "来源版本不属于该 Idea", "SCOPE_DENIED")
            registered = {variant["base"], variant["commit"]} | {
                cp["commit"]
                for cp in c.items("checkpoint", variant=variant["id"])
                if cp.get("commit")
            }
            require(
                item.get("commit") in registered,
                "提交不在所选方案版本中，请重新选择",
                "STALE_REVISION",
            )
        chosen = item["commit"] if variant else None
        links = {
            "idea": [parent["goal"], parent["guidance"]],
            "theory": [parent["constraints"], parent["acceptance"]],
            "experiment": [
                t["id"] for t in c.items("task", idea=parent["id"]) if t["status"] == "succeeded"
            ],
            "failures": [
                t["id"] for t in c.items("task", idea=parent["id"]) if t["status"] == "failed"
            ]
            + [m["id"] for m in c.items("memory", idea=parent["id"]) if m["category"] == "failure"],
            "references": [t["id"] for t in c.items("reference", idea=parent["id"])],
            "summary": [
                m["id"] for m in c.items("memory", idea=parent["id"]) if m["category"] != "failure"
            ],
            "weights": [
                t["id"] for t in c.items("asset", idea=parent["id"]) if t["type"] == "weights"
            ],
            "environment": [
                t["id"] for t in c.items("asset", idea=parent["id"]) if t["type"] == "environment"
            ],
        }
        if chosen:
            links["code"] = [chosen]
        v = c.create(
            "snapshot",
            dict(
                idea=parent["id"],
                source_rev=parent["revision"],
                name=parent["name"],
                variant=item.get("variant"),
                commit=chosen,
                links=links,
                cutoff=c.cutoff(),
            ),
        )
        return {
            "idea": parent["id"],
            "name": parent["name"],
            "snapshot": v["id"],
            "variant": v["variant"],
            "commit": chosen,
            "options": list(links),
            "counts": {k: len([s for s in values if s]) for k, values in links.items()},
        }

    def _parents(self, c, idea, inputs):
        require(isinstance(inputs, list) and inputs, "至少选择一个来源")
        acyclic(
            {x["id"] for x in c.items("idea")}, idea["id"], [x["idea"] for x in inputs], c.edges()
        )
        existing = {e["parent"] for e in c.edges() if e["child"] == idea["id"]}
        require(not any(i["idea"] in existing for i in inputs), "该继承关系已经存在", "CONFLICT")
        return [self._snap(c, r) for r in inputs]

    def idea_propose(self, c, a):
        c.project()
        name, goal = field(a, "name", 100), field(a, "goal")
        direction = field(a, "direction", 100, True) or "未分组"
        origin = c.auth["role"]
        draft=getattr(c.store,"autonomous",False) and origin!="human" and not a.get("parents") and not a.get("activate")
        proposed = bool(a.get("parents")) or (origin != "human" and not draft)
        o = c.create(
            "idea",
            dict(
                name=name,
                goal=goal,
                direction=direction,
                number=len(c.items("idea")) + 1,
                paragraphs=fragments(a),
                guidance=field(a, "guidance", 4000, True),
                constraints=field(a, "constraints", 4000, True),
                acceptance=field(a, "acceptance", 4000, True),
                status="pending" if proposed else ("draft" if a.get("draft") or draft else "active"),
                conclusion="尚未验证",
                conclusion_evidence=[],
                origin=origin,
            ),
        )
        c.event("idea.proposed", o["id"], name=name, status=o["status"], direction=direction)
        if proposed:
            parents = self._parents(c, o, a["parents"]) if a.get("parents") else []
            self._decision(
                c,
                "inherit" if parents else "idea",
                o["id"],
                name,
                {"parents": parents, "goal": goal, "new": True},
                o["id"],
                o["revision"],
            )
        return o

    def idea_extend(self, c, a):
        o = c.get(a["id"], "idea", a["revision"])
        c.require_human()
        require(o["status"] != "pending", "待审时不能修改提案")
        changes = {}
        if "paragraphs" in a:
            changes["paragraphs"] = o["paragraphs"] + fragments(a)
        if "status" in a:
            require(a["status"] in STATES and a["status"] != "pending", "管理状态无效")
            changes["status"] = a["status"]
        for key in ("direction", "constraints", "guidance", "acceptance"):
            if key in a:
                changes[key] = field(
                    a, key, 100 if key == "direction" else 4000, key != "direction"
                )
        if "conclusion" in a:
            require(a["conclusion"] in CONCLUSIONS, "结论无效")
            text = field(a, "scope")
            evidence = [c.get(k) for k in a.get("evidence", [])]
            require(
                evidence
                and all(
                    x["kind"] in ("task", "memory", "evidence") and x.get("idea") == o["id"]
                    for x in evidence
                ),
                "请选择属于此 Idea 的证据",
            )
            changes.update(
                conclusion=a["conclusion"], conclusion_scope=text, conclusion_evidence=a["evidence"]
            )
            seq = c.event("idea.conclusion", o["id"], **changes)
            c.summarize(
                o["id"], a["conclusion"] + " · " + text, "conclusion", seq, evidence=a["evidence"]
            )
        require(changes, "缺少更新内容")
        updated = c.update(o, **changes)
        c.event("idea.updated", o["id"], changed=list(changes), revision=updated["revision"])
        return updated

    def idea_inherit(self, c, a):
        o = c.get(a["id"], "idea", a["revision"])
        parents = self._parents(c, o, a["parents"])
        return self._decision(
            c,
            "inherit",
            o["id"],
            o["name"],
            {"parents": parents, "goal": o["goal"], "new": o["status"] == "pending"},
            o["id"],
            o["revision"],
        )

    def _variant(self, c, idea, name, base, **extra):
        require(idea["status"] == "active", "仅已激活 Idea 可创建方案", "NEEDS_APPROVAL")
        c.store.space(1048576 + (c.project().get("manifest") or {}).get("size", 0))
        ref = uid("variant")
        c.repo.checkout(ref, base)
        v = c.create(
            "variant",
            dict(
                name=name,
                idea=idea["id"],
                base=base,
                commit=base,
                status="unverified",
                path="projects/" + c.pid + "/trees/" + ref,
                **extra,
            ),
            ref,
        )
        c.event("variant.created", v["id"], idea=idea["id"], commit=base, name=name)
        return v

    def variant_create(self, c, a):
        idea = c.get(a["idea"], "idea", a["revision"])
        p = c.project()
        base = idea.get("start") or p["base"]
        if a.get("from_variant"):
            v = c.get(a["from_variant"], "variant")
            require(
                v["idea"] == idea["id"] and v["commit"] == a.get("commit"),
                "只能复制同一目标下的确定版本",
                "SCOPE_DENIED",
            )
            base = v["commit"]
        return self._variant(c, idea, field(a, "name", 100), base)

    def variant_save(self, c, a):
        v = c.get(a["id"], "variant", a["revision"])
        if a.get("task"):
            require(
                c.get(a["task"], "task")["variant"] == v["id"],
                "任务与代码方案不匹配",
                "SCOPE_DENIED",
            )
        require(c.get(v["idea"], "idea")["status"] == "active", "Idea 未激活")
        require(
            c.writer_for(v["id"]) in (None, c.actor),
            "方案已有写入者。请在独立副本修改或先撤销写入授权。",
            "CONFLICT",
        )
        message = field(a, "reason", 1200)
        p = c.project()
        changes = a.get("changes")
        if a.get("fixture_module"):
            from .sample import ORDER, fixture_change

            mod = a["fixture_module"]
            require(
                p["fixture"] and mod in ORDER and v["base"] == p["base"], "此操作仅用于合成样例"
            )
            changes = fixture_change(
                c.repo.read(p["base"], "main.py").decode(),
                mod,
                (self.resources / "fixtures/modules" / (mod + ".py")).read_text(encoding="utf8"),
            )
        if changes is not None:
            c.store.space(len(serial(changes).encode()) * 4 + 1048576)
            c.repo.write(v["id"], changes, v["commit"])
        else:
            c.require_human()
        head, files = c.repo.commit(v["id"], message, v["commit"])
        c.repo.verify_original(p.get("manifest"))
        if head == v["commit"]:
            c.checkpoint(
                "change",
                head,
                variant=v["id"],
                idea=v["idea"],
                task=a.get("task"),
                reason=message,
                manifest=files,
                status="unchanged",
            )
            return v
        cp = c.checkpoint(
            "change",
            head,
            variant=v["id"],
            idea=v["idea"],
            task=a.get("task"),
            reason=message,
            manifest=files,
            status="unverified",
            previous=v["commit"],
        )
        change = {"commit": head, "status": "unverified", "checkpoint": cp["id"], "conflicts": []}
        if a.get("fixture_module"):
            change["module"] = a["fixture_module"]
        return c.update(v, **change)

    def variant_promote(self, c, a):
        v = c.get(a["id"], "variant", a["revision"])
        o = c.get(v["idea"], "idea")
        return self.idea_propose(
            c,
            dict(
                name=field(a, "name", 100),
                direction=o["direction"],
                goal=field(a, "goal"),
                paragraphs=a.get("paragraphs")
                or ["由 " + o["name"] + " / " + v["name"] + " 提升，保留原方案历史。"],
                constraints=o["constraints"],
                guidance=o["guidance"],
                acceptance=o["acceptance"],
                parents=[dict(idea=o["id"], variant=v["id"], commit=v["commit"])],
            ),
        )

    def _inherit(self, c, d, a):
        o = c.get(d["subject"], "idea", d["subject_rev"])
        parents = d["details"]["parents"]
        inputs = selected(parents, a.get("parents", []))
        acyclic({x["id"] for x in c.items("idea")}, o["id"], [x["idea"] for x in inputs], c.edges())
        sources = []
        start = None
        for choice in inputs:
            snap = c.get(choice["snapshot"], "snapshot")
            require(
                snap["idea"] == choice["idea"] and set(choice["take"]) <= snap["links"].keys(),
                "选项与冻结快照不匹配",
                "STALE_REVISION",
            )
            taken = {k: snap["links"][k] for k in choice["take"]}
            require(all(any(v) for v in taken.values()), "所选范围没有可继承的材料，请重新勾选")
            if "code" in taken:
                if choice.get("primary"):
                    start = snap["commit"]
                sources.append(snap)
            c.edge(
                snap["idea"],
                o["id"],
                dict(
                    snapshot=snap["id"],
                    decision=d["id"],
                    take=choice["take"],
                    selected=taken,
                    primary=bool(choice.get("primary")),
                ),
            )
        if d["details"]["new"]:
            o = c.update(o, status="active", start=start or c.project()["base"])
        if start:
            v = self._variant(c, o, "继承方案", start, source_decision=d["id"])
            if len(sources) > 1:
                self.merge_parents(c, v, sources, start)
                merged = c.get(v["id"], "variant")
                if merged["status"] != "conflict" and d["details"]["new"]:
                    o = c.update(o, start=merged["commit"])
        return o

    def question_ask(self, c, a):
        idea = c.get(a["idea"], "idea") if a.get("idea") else None
        subject = idea["id"] if idea else c.pid
        if a.get("task"):
            task = c.get(a["task"], "task")
            require(idea and task["idea"] == idea["id"], "问题与任务不匹配")
        return self._decision(
            c,
            "question",
            subject,
            field(a, "title", 250),
            {
                "context": field(a, "context"),
                "options": field(a, "options", 4000, True),
                "recommendation": field(a, "recommendation", 4000, True),
                "task": a.get("task"),
            },
            idea["id"] if idea else None,
        )

    def decision_apply(self, c, a):
        c.require_human()
        d = c.get(a["id"], "decision", a["revision"])
        require(
            d["status"] == "pending" and d["expires"] > time.time(),
            "审批已结束或过期",
            "STALE_REVISION",
        )
        require(
            a.get("signature") == d["signature"] == fingerprint(d["details"]),
            "审批范围已改变",
            "STALE_REVISION",
        )
        action = a["decision"]
        question = d["type"] == "question"
        require(
            action in (("answer",) if question else ("approve", "reject")),
            "回答不能代替审批",
            "SCOPE_DENIED",
        )
        note = field(a, "note", 4000, not question)
        indices = []
        if action == "approve":
            if d["type"] in ("inherit", "idea"):
                self._inherit(c, d, a)
            elif d["type"] in ("round", "next_round", "high_gpu", "scope"):
                indices = self.approve_round(c, d, a)["selected"]
            elif d["type"]=="continuation":
                require(getattr(c.store,"autonomous",False),"新规则未启用")
            elif d["type"] == "reconstruction":
                self.approve_reconstruction(c, d, a)
            else:
                self._special_approval(c, d)
        elif action == "reject" and d["type"] in ("round", "next_round", "high_gpu", "scope"):
            r = c.get(d["subject"], "round", d["subject_rev"])
            c.update(r, status="rejected")
        elif action == "reject" and d["type"] in ("inherit", "idea") and d["details"]["new"]:
            o = c.get(d["subject"], "idea", d["subject_rev"])
            c.update(o, status="draft")
        saved = c.update(
            d,
            status={"answer": "answered", "approve": "approved", "reject": "rejected"}[action],
            note=note,
            decider=c.actor,
            decided=now(),
            selection=a.get("parents", []),
            selected=indices,
            via=c.auth.get("channel", "local"),
            review_run=c.auth.get("review_run"),
            run_selected=a.get("run_selected") is True,
        )
        if d["type"]=="continuation" and action=="approve":
            from .validation_gpu import resume
            resume(c,saved,a.get("external") is True)
        seq = c.event(
            "question.answered" if question else "decision.closed",
            d["id"],
            decision=action,
            subject=d["subject"],
            title=d["title"],
            note=note,
        )
        c.summarize(
            d["idea"],
            d["title"] + " · " + saved["status"] + " " + note,
            "decision",
            seq,
            source=d["id"],
        )
        self._after_review(c, saved, a, action == "approve")
        if d["idea"]:
            c.summarize(
                None,
                c.get(d["idea"], "idea")["name"] + " · " + d["title"] + " · " + saved["status"],
                "decision",
                source=d["id"],
            )
        return saved
