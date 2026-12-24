"""T01–T22：仅使用新建的临时样本，不调用付费模型或 GPU。"""

import contextlib
import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from server import (
    backup,
    capacity,
    demo,
    engine,
    limits,
    policies,
    pool,
    rules,
    safety,
    storage,
    worker,
    works,
)
from server.rules import Problem
from server.storage import Context, uid
from tests.research_cases import V02
from tests.mobile_cases import MobileCases
from tests.desktop_cases import DesktopCases
from tests.reconstruction_cases import ReconstructionCases
from tests.local_import_cases import LocalImportCases
from tests.validation_cases import ValidationCases

RESOURCES = Path(__file__).resolve().parents[1]
WORKER = RESOURCES / "server" / "worker.py"
SCHEMA = (RESOURCES / "migrations" / "001.sql").read_text(encoding="utf8")
TEST_ROOT = None


class Lab(
    ValidationCases,
    LocalImportCases,
    ReconstructionCases,
    DesktopCases,
    MobileCases,
    V02,
    unittest.TestCase,
):
    def test_T20_real_service_restart(self):
        """只中断本测试创建、持有 Popen 句柄的隔离服务，执行器与外部进程不受影响。"""
        self.project()
        v = self.variant(self.idea())
        v = self.save(
            v,
            {
                "main.py": 'import time, json\ntime.sleep(2.8)\nprint(json.dumps({"metrics":{"checks":1}}))\n'
            },
        )
        self.call("control.start")
        task = self.enqueue(self.plan(v, timeout=10, seconds_budget=10), all=True)[
            "tasks"
        ][0]
        (self.s.root / "state/.research-hub").write_text("v1\n")
        args = [
            "/usr/bin/python3",
            "-E",
            "-s",
            "-B",
            str(RESOURCES / "research.py"),
            "serve",
            "--root",
            str(self.s.root),
            "--budget-mib",
            "80",
            "--port",
            "0",
        ]

        def start():
            return subprocess.Popen(
                args,
                cwd=RESOURCES,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )

        def wait_for(status):
            limit = time.monotonic() + 14
            while time.monotonic() < limit:
                row = self.snap()["task"][0]
                if row["status"] == status:
                    return row
                time.sleep(0.06)
            self.fail("隔离任务未达到指定状态 " + status + " / " + row["status"])

        child = start()
        try:
            first = wait_for("running")
            self.assertTrue((self.s.root / first["path"] / "go.json").is_file())
            self.assertIsNone(child.poll())
            child.kill()
            child.wait(4)
            child = start()
            saved = wait_for("succeeded")
            self.assertEqual(saved["id"], task["id"])
            self.assertEqual(saved["pre"], first["pre"])
            self.assertEqual(saved["metrics"], {"checks": 1})
            for topic in (
                "worker.spawned",
                "experiment.started",
                "experiment.finished",
            ):
                self.assertEqual(
                    len(self.call("trace.search", dict(topic=topic))["items"]), 1
                )
        finally:
            if child.poll() is None:
                child.terminate()
            child.wait(10)
            self.assertEqual(child.returncode, 0)

    def test_T04_historical_commit_is_immutable(self):
        self.project()
        original = self.idea("版本选择")
        v1 = self.variant(original, "curve")
        v2 = self.save(v1, {"newer.py": "print('not selected')"})
        child = self.idea(
            "派生历史版本",
            parents=[
                {"idea": original["id"], "variant": v2["id"], "commit": v1["commit"]}
            ],
        )
        d = self.snap()["decision"][-1]
        self.dec(
            d,
            parents=[
                dict(
                    idea=original["id"],
                    snapshot=d["details"]["parents"][0]["snapshot"],
                    take=["code"],
                    primary=True,
                )
            ],
        )
        copy = next(v for v in self.snap()["variant"] if v["idea"] == child["id"])
        self.assertEqual(copy["commit"], v1["commit"])
        self.assertNotIn(
            "newer.py", self.call("variant.diff", {"id": copy["id"]})["all"]
        )

    def test_T18_scoped_cpu_registration_and_revocation(self):
        self.project()
        i = self.idea()
        first = self.variant(i, "curve")
        other = self.variant(i, "edge")
        approved = self.plan(first)
        second = self.plan(other)
        actions = ["round.list", "experiment.enqueue", "variant.diff", "task.status"]
        auth = self.grant(i["id"], actions, variant=first["id"])
        self.assertEqual(
            self.call("variant.diff", dict(id=first["id"]), auth=auth)["revision"],
            first["revision"],
        )
        scope = self.call("round.list", dict(variant=first["id"]), auth=auth)["items"]
        self.assertEqual([r["id"] for r in scope], [approved["id"]])
        self.expect(
            "SCOPE_DENIED",
            lambda: self.call(
                "experiment.enqueue",
                dict(round=second["id"], revision=second["revision"], all=True),
                auth=auth,
            ),
        )
        registered = self.call(
            "experiment.enqueue",
            dict(round=approved["id"], revision=approved["revision"], all=True),
            auth=auth,
        )
        self.assertEqual(registered["tasks"][0]["status"], "queued")
        self.call("grant.revoke", dict(target_actor=auth["actor"]))
        self.call("control.start")
        self.h.tick()
        self.assertFalse(self.h.processes)
        self.assertEqual(self.snap()["task"][0]["status"], "cancelled")

    def test_T18_agent_expiry_and_reply(self):
        self.project()
        i = self.idea()
        v = self.variant(i, "curve")
        self.call(
            "session.bind", dict(idea=i["id"], revision=1, thread="temporary-thread")
        )
        auth = self.grant(
            i["id"],
            ["question.ask", "session.mail", "experiment.enqueue"],
            variant=v["id"],
            thread="temporary-thread",
        )
        q = self.call(
            "question.ask",
            dict(idea=i["id"], title="口径", context="用哪种范围？"),
            auth=auth,
        )
        self.dec(q, "answer", note="仍用固定十五点")
        response = self.call("session.mail", dict(idea=i["id"]), auth=auth)
        self.assertEqual(response["decisions"][0]["note"], "仍用固定十五点")
        r = self.plan(v)
        self.call(
            "experiment.enqueue",
            dict(round=r["id"], revision=r["revision"], all=True),
            auth=auth,
        )
        with self.tx(True) as c:
            c.db.execute(
                "UPDATE authorities SET expires=0 WHERE actor=?", (auth["actor"],)
            )
        self.call("control.start")
        self.h.tick()
        self.assertEqual(self.snap()["task"][0]["status"], "cancelled")
        self.assertFalse(self.h.processes)

    def setUp(self):
        if TEST_ROOT is None:
            raise RuntimeError("请通过 accept.py 指定测试目录")
        self.tmp = Path(tempfile.mkdtemp(prefix="yt-", dir=TEST_ROOT))
        self.s = storage.Store(self.tmp / "data", 80 << 20, SCHEMA)
        self.h = engine.Hub(self.s, RESOURCES, True)
        self.h.worker_file = WORKER
        self.user = dict(actor="tester", role="human")
        self.p = None
        self.serial = 0

    def tearDown(self):
        for p in self.h.processes.values():
            if p.poll() is None:
                p.wait(17)

        def retry(fun, path, error):
            os.chmod(Path(path).parent, 0o700)
            os.chmod(path, 0o700)
            fun(path)

        assert self.tmp.resolve().parent == Path(
            TEST_ROOT
        ).resolve() and self.tmp.name.startswith("yt-")
        shutil.rmtree(self.tmp, onerror=retry)

    def call(self, action, data=None, rid=None, auth=None):
        return self.h.command(
            auth or self.user,
            dict(
                action=action,
                args=data or {},
                request_id=rid or uid("accept"),
                project=None if action in engine.PRE_PROJECT else self.p,
            ),
        )

    def expect(self, code, fun):
        with self.assertRaises(Problem) as raised:
            fun()
        self.assertEqual(raised.exception.code, code)

    def project(self, seed=False, empty=False):
        args = {"name": "隔离测试", "goal": "合成 CPU 对照", "skip": True}
        if not empty:
            args.update(
                source="@fixture",
                paper="合成测试，无真实论文",
                confirmed=True,
                signature=self.call("import.preview", {"source": "@fixture"})[
                    "signature"
                ],
            )
        p = self.call("demo.prepare" if seed else "project.create", args)
        self.p = p["id"]
        return p

    @contextlib.contextmanager
    def tx(self, write=False):
        with self.s.tx(write) as db:
            yield Context(self.s, db, self.p, self.user, uid("test"))

    def snap(self):
        return self.h.snapshot(self.user, self.p)

    def idea(self, name="研究问题", **more):
        return self.call(
            "idea.propose",
            dict(
                name=name,
                goal="保留结构",
                paragraphs=["优先考虑曲率。", "可另找方法。"],
                guidance="优先考虑曲率",
                constraints="不得改变评价划分",
                **more,
            ),
        )

    def variant(self, i, module=None):
        v = self.call(
            "variant.create",
            dict(name=module or "隔离方案", idea=i["id"], revision=i["revision"]),
        )
        if module:
            v = self.call(
                "variant.save",
                dict(id=v["id"], revision=1, reason="样例实现", fixture_module=module),
            )
        return v

    def save(self, v, changes):
        return self.call(
            "variant.save",
            dict(
                id=v["id"], revision=v["revision"], reason="测试修改", changes=changes
            ),
        )

    def dec(self, d, decision="approve", **more):
        return self.call(
            "decision.apply",
            dict(
                id=d["id"],
                revision=d["revision"],
                signature=d["signature"],
                decision=decision,
                **more,
            ),
        )

    def plan(self, v, **edits):
        body = demo.fixture_round(v, strengths=[1.0])
        body.update(edits)
        r = self.call("round.propose", body)
        d = next(x for x in self.snap()["decision"] if x["subject"] == r["id"])
        self.dec(d)
        with self.tx() as c:
            return c.get(r["id"])

    def enqueue(self, r, **edits):
        return self.call(
            "experiment.enqueue", dict(round=r["id"], revision=r["revision"], **edits)
        )

    def until(self, predicate, wait=10):
        end = time.monotonic() + wait
        while time.monotonic() < end:
            self.h.tick()
            status = self.snap()
            if predicate(status):
                return status
            time.sleep(0.07)
        self.fail(
            "超时 " + str([(x["status"], x.get("reason")) for x in self.snap()["task"]])
        )

    def finish(self):
        return self.until(
            lambda s: all(t["status"] in rules.TERMINAL for t in s["task"])
        )

    def integrate(self, w):
        return self.call(
            "work.integrate",
            dict(
                id=w["id"],
                revision=w["revision"],
                signature=w["signature"],
                verify=True,
            ),
        )

    def grant(self, idea, actions, role="agent", **more):
        fresh = self.call(
            "grant.issue",
            dict(minutes=5, role=role, idea=idea, actions=actions, **more),
        )
        return engine.authenticate_agent(
            self.s, fresh["access_once"], more.get("thread", "")
        )

    def test_T01_origin_and_reproduction(self):
        p = self.project()
        self.assertEqual(p["reproduction"], "skipped")
        source = p["original"]
        self.variant(self.idea())
        with self.tx() as c:
            self.expect("CONFLICT", lambda: c.repo.initial())
        self.call("reproduction.set", dict(revision=1, status="prepare"))
        v = self.snap()["variant"][-1]
        v = self.save(v, {"notes.md": "只在复现分支适配"})
        self.assertNotEqual(v["commit"], source)
        rnd = self.plan(
            v,
            paper_metrics={"z_mae": 0.122, "other_benchmark": 2.0},
            protocol_gap="合成回归样本的固定对照",
            comparable=True,
        )
        self.enqueue(rnd, all=True)
        self.call("control.start")
        final = self.finish()["project"]
        self.assertEqual(
            (final["original"], final["reproduction"]), (source, "completed")
        )
        self.assertEqual(
            final["replication_result"]["difference_if_comparable"], {"z_mae": 0.0}
        )
        self.assertEqual(final["replication_result"]["unmatched"], ["other_benchmark"])
        blank = self.project(empty=True)
        self.assertIsNone(blank["original"])
        self.save(self.variant(self.idea()), {"first.py": "print(1)"})

    def test_T02_explicit_edit_cannot_replace_uncommitted_work(self):
        self.project()
        v = self.variant(self.idea())
        with self.tx() as c:
            tree = c.repo.tree(v["id"])
        (tree / "local.py").write_text("# manual change")
        self.expect("CONFLICT", lambda: self.save(v, {"local.py": "# overwrite"}))
        self.assertEqual((tree / "local.py").read_text(), "# manual change")
        (tree / "__pycache__").mkdir()
        (tree / "__pycache__/ignore.pyc").write_bytes(b"ignored")
        saved = self.call(
            "variant.save",
            dict(id=v["id"], revision=v["revision"], reason="登记本地改动"),
        )
        self.assertEqual(
            self.call("variant.diff", dict(id=v["id"]))["files"], ["local.py"]
        )
        self.save(saved, {"local.py": "# reviewed"})

    def test_T02_two_writers(self):
        p = self.project()
        i = self.idea()
        variants = [self.variant(i) for _ in range(2)]
        with self.tx() as c:
            repo = c.repo
            original = repo.read(p["base"], "main.py")

            def write(j):
                path = repo.tree(variants[j]["id"]) / "main.py"
                path.write_text(str(j))
                return path.read_text()

            with ThreadPoolExecutor(2) as ex:
                self.assertEqual(list(ex.map(write, range(2))), ["0", "1"])
            for j, v in enumerate(variants):
                commit, _ = repo.commit(v["id"], "parallel", p["base"])
                self.assertEqual(repo.read(commit, "main.py"), str(j).encode())
            repo.verify_original(p["manifest"])
            self.assertEqual(repo.read(p["base"], "main.py"), original)

    def test_T03_graph_and_concurrent_edges(self):
        self.project()
        first = self.idea()
        parent = first
        for n in range(5):
            new = self.idea(str(n), parents=[{"idea": parent["id"]}])
            d = self.snap()["decision"][-1]
            self.dec(
                d,
                parents=[
                    dict(
                        idea=parent["id"],
                        snapshot=d["details"]["parents"][0]["snapshot"],
                        take=["idea"],
                    )
                ],
            )
            parent = new
        for par in [first, parent]:
            self.expect(
                "CYCLE",
                lambda: self.call(
                    "idea.inherit",
                    dict(id=first["id"], revision=1, parents=[{"idea": par["id"]}]),
                ),
            )
        a, b = self.idea("a"), self.idea("b")

        def edge(x, y):
            with self.tx(True) as c:
                try:
                    c.edge(x, y, {})
                    return True
                except sqlite3.IntegrityError:
                    return False

        with ThreadPoolExecutor(2) as ex:
            self.assertEqual(
                sum(
                    ex.map(
                        lambda pair: edge(*pair),
                        [(a["id"], b["id"]), (b["id"], a["id"])],
                    )
                ),
                1,
            )
        v = self.variant(first, "edge")
        asset = self.call(
            "asset.register",
            dict(
                name="asset",
                type="code",
                variant=v["id"],
                location="edge.py",
                commit=v["commit"],
            ),
        )
        self.project(empty=True)
        self.expect("SCOPE_DENIED", lambda: self.idea(parents=[{"idea": first["id"]}]))
        self.expect(
            "SCOPE_DENIED", lambda: self.call("asset.check", dict(id=asset["id"]))
        )
        self.assertEqual(self.snap()["edges"], [])

    def test_T04_review_and_pinned_scope(self):
        self.project()
        i1, i2 = self.idea("I1"), self.idea("I2")
        self.variant(i1, "curve")
        v1, v2 = self.variant(i1, "edge"), self.variant(i2, "spike")
        f = self.call(
            "memory.add",
            dict(
                idea=i2["id"],
                category="failure",
                text="隔离样例：先平滑后尖峰校正没有独立作用。",
                sources=[i2["id"]],
            ),
        )
        links = [
            dict(idea=v["idea"], variant=v["id"], commit=v["commit"]) for v in (v1, v2)
        ]
        i6 = self.idea("I6", parents=links)
        s = self.snap()
        self.assertFalse(any(x["idea"] == i6["id"] for x in s["variant"]))
        d = s["decision"][-1]
        args = [
            dict(
                idea=z["idea"],
                snapshot=z["snapshot"],
                take=["code"] if j == 0 else ["failures"],
                primary=j == 0,
            )
            for j, z in enumerate(d["details"]["parents"])
        ]
        self.expect(
            "STALE_REVISION",
            lambda: self.dec(d, parents=[dict(args[0], snapshot="swapped"), args[1]]),
        )
        self.save(v1, {"future.py": "# parent advanced"})
        self.dec(d, parents=args)
        self.expect("STALE_REVISION", lambda: self.dec(d, parents=args))
        with self.tx() as c:
            copy = c.items("variant", idea=i6["id"])[0]
            self.assertEqual(copy["commit"], v1["commit"])
            files = c.repo.paths(copy["commit"])
            self.assertIn("edge.py", files)
            self.assertNotIn("spike.py", files)
            self.assertNotIn("future.py", files)
            self.assertEqual(c.edges()[-1]["selected"]["failures"], [f["id"]])

    def test_T05_promote_and_agent_proposal(self):
        self.project()
        i = self.idea()
        v = self.variant(i, "edge")
        self.variant(i, "curve")
        self.call("session.bind", dict(idea=i["id"], revision=1, thread="test-thread"))
        r = self.plan(v)
        self.enqueue(r, all=True)
        new = self.call(
            "variant.promote",
            dict(id=v["id"], revision=v["revision"], name="child", goal="改进边界"),
        )
        self.assertEqual(new["status"], "pending")
        self.assertEqual(len(self.snap()["variant"]), 2)
        self.assertEqual(len(self.snap()["binding"]), 1)
        self.assertEqual(len(self.snap()["task"]), 1)
        auth = self.grant(None, ["idea.propose"])
        proposal = self.call(
            "idea.propose",
            dict(name="test", goal="test", paragraphs=["line1", "line2"]),
            auth=auth,
        )
        self.expect("NEEDS_APPROVAL", lambda: self.variant(proposal))

    def test_T06_parallel_status(self):
        self.project()
        i = self.idea()
        v = self.variant(i, "curve")
        other = self.variant(i, "edge")
        mem = self.call(
            "memory.add",
            dict(
                category="summary", text="对照样本初测", idea=i["id"], sources=[i["id"]]
            ),
        )
        self.call(
            "idea.extend",
            dict(
                id=i["id"],
                revision=1,
                conclusion="部分有效",
                scope="合成对照",
                evidence=[mem["id"]],
            ),
        )
        self.call(
            "question.ask", dict(idea=other["idea"], title="边界项", context="是否保留")
        )
        r = self.plan(v)
        self.enqueue(r, all=True)
        self.call("control.start")
        s = self.until(lambda s: s["task"][0]["status"] == "running")
        x = s["idea"][0]
        self.assertEqual((x["status"], x["conclusion"]), ("active", "部分有效"))
        self.assertEqual(x["execution"], {"实验": 1, "等待人工决策": 1})
        self.finish()

    def test_T07_freeze_checkpoints(self):
        self.project(True)
        s = self.snap()
        self.dec(s["decision"][-1])
        r = self.snap()["round"][0]
        v = next(v for v in s["variant"] if v["id"] == r["variant"])
        self.enqueue(r, config={"strength": 1.0})
        self.save(v, {"later.py": "print(1)"})
        self.call("control.start")
        t = self.finish()["task"][0]
        self.assertEqual(t["commit"], v["commit"])
        self.assertEqual(t["config"], {"strength": 1})
        self.integrate(s["work"][0])
        self.assertEqual(
            {x["trigger"] for x in self.snap()["checkpoint"]},
            {"change", "pre_run", "finish", "pre_merge", "post_merge"},
        )
        self.expect(
            "MISSING_INPUT", lambda: self.plan(s["variant"][0], dataset="absent.json")
        )

    def test_T08_clean_exports_and_negative(self):
        self.project(True)
        s = self.snap()
        items = [i for w in s["work"] for i in w["plan"]["items"]]
        all5 = self.call(
            "work.plan", dict(name="all-five", goal="全部五项", items=items)
        )
        for w in s["work"] + [all5]:
            result = self.integrate(w)
            self.assertEqual(result["status"], "runnable", result.get("receipt"))
            exported = self.s.root / result["path"]
            self.assertFalse(list(exported.rglob(".git")))
            clone = self.tmp / uid("clean")
            shutil.copytree(exported, clone)
            out = works.standalone_check(clone,self.h.cpu_runtime)
            self.assertEqual(out["status"], "runnable")
            self.assertTrue(all(n > 0 for n in out["ablation_changed_rows"].values()))
            if w == s["work"][0]:
                main = clone / "main.py"
                src = main.read_bytes().decode("utf8")
                main.write_text(src.replace("if skip != 'chroma':", "if False:"))
                if os.name=="nt":
                    from server.win_host import classic_verify
                    ret=classic_verify(clone,self.h.cpu_runtime,["main.py"])
                else:
                    ret = subprocess.run(
                        worker.sandbox(clone, ["main.py"], 4), capture_output=True
                    )
                self.assertEqual(ret.returncode, 0)
                bad = works.standalone_check(clone,self.h.cpu_runtime)
                self.assertEqual(bad["status"], "failed")
                self.assertIn("chroma", bad["reason"])
                main.write_bytes(src.encode("utf8"))
                self.assertEqual(works.standalone_check(clone,self.h.cpu_runtime)["status"], "runnable")
                main.write_text(
                    src.replace(
                        "points = chroma.apply(points, strength)",
                        "points = list(points)",
                    )
                )
                self.assertEqual(works.standalone_check(clone,self.h.cpu_runtime)["status"], "failed")

    def test_T09_missing_dependency(self):
        self.project()
        v = self.variant(self.idea())
        v = self.save(
            v, {"m.py": "import required_unselected\n", "omitted.py": "print(1)"}
        )
        item = dict(
            variant=v["id"],
            commit=v["commit"],
            idea=v["idea"],
            name="m",
            files=["m.py"],
            requires=["other"],
            unit=["m.py"],
            ablation=["m.py"],
        )
        plan = self.call(
            "work.plan",
            dict(
                name="blocked",
                goal="hidden",
                custom=True,
                items=[item],
                command=["main.py"],
                expected={"metrics": {}},
                dependencies="Python",
                data="sample.json",
            ),
        )
        self.assertEqual(plan["status"], "conflict")
        self.assertIn("required_unselected", "".join(plan["conflicts"]))
        self.expect("CONFLICT", lambda: self.integrate(plan))
        self.assertEqual(self.snap()["variant"][0]["commit"], v["commit"])
        q = self.variant(self.idea("unaffected"), "edge")
        r = self.plan(q)
        self.enqueue(r, all=True)
        self.call("control.start")
        self.assertEqual(self.finish()["task"][0]["status"], "succeeded")

    def test_T10_manual_pairing_only(self):
        self.project()
        i = self.idea()
        other = self.idea("other")

        def bind(x):
            try:
                self.call(
                    "session.bind", dict(idea=x["id"], revision=1, thread="demo-thread")
                )
                return True
            except Problem as error:
                self.assertEqual(error.code, "CONFLICT")
                return False

        with ThreadPoolExecutor(2) as ex:
            self.assertEqual(sum(ex.map(bind, [i, other])), 1)
        idea = self.snap()["binding"][0]["idea"]
        cap = self.grant(idea, ["session.post", "session.mail"], thread="demo-thread")
        self.call(
            "session.post", dict(idea=idea, subject="marker", text="test-in"), auth=cap
        )
        self.call("session.post", dict(idea=idea, subject="reply", text="test-out"))
        first = self.call("session.mail", {"idea": idea}, auth=cap)
        self.assertEqual([x["seq"] for x in first["items"]], [1, 2])
        self.assertEqual(
            self.call("session.mail", {"idea": idea, "after": 1}, auth=cap)["items"][0][
                "text"
            ],
            "test-out",
        )
        self.assertFalse(self.snap()["binding"][0]["verified"])

    def test_T11_budget_and_corrections(self):
        self.project()
        i = self.idea()
        v = self.variant(i)
        marker = "do-not-include-zz"
        with self.tx(True) as c:
            for n in range(100):
                c.event("test.noise", i["id"], label=marker + str(n))
        base = dict(idea=i["id"], variant=v["id"])
        for level in range(3):
            answer = self.call("context.get", dict(base, depth=level))
            self.assertNotIn(marker, rules.serial(answer))
            self.assertIn("constraints", answer["L0"])
            if level:
                self.assertNotIn("L2", answer)
        self.expect(
            "CONTEXT_BUDGET", lambda: self.call("context.get", dict(base, budget=128))
        )
        hits = self.call("trace.search", dict(q=marker, limit=4))
        self.assertEqual((len(hits["items"]), hits["remaining"]), (4, 96))
        mem = self.call(
            "memory.add", dict(idea=i["id"], category="hypothesis", text="旧假设")
        )
        self.call(
            "memory.add",
            dict(
                idea=i["id"], category="correction", text="已更正", sources=[mem["id"]]
            ),
        )
        self.assertTrue(self.call("context.get", base)["L2"][-1]["corrected"])

    def test_T12_handoff_and_offline(self):
        self.project()
        i = self.idea()
        v = self.variant(i, "curve")
        self.call(
            "question.ask", dict(idea=i["id"], title="是否采用", context="需要确认方向")
        )
        source = "07_System/Templates/isolated.md"
        note = dict(
            file_path=source,
            permalink="demo/isolated",
            checksum="f" * 64,
            title="隔离样例",
            content="do not persist this content",
            start_line=1,
            end_line=5,
        )
        with patch.object(self.h.knowledge, "excerpt", return_value=note):
            ref = self.call(
                "reference.add",
                dict(idea=i["id"], source=source, checksum=note["checksum"]),
            )
        self.assertNotIn("content", ref)
        for failure in (PermissionError(), ConnectionError()):
            with patch.object(self.h.knowledge, "excerpt", side_effect=failure):
                self.assertIn(
                    "未刷新", self.call("reference.read", dict(id=ref["id"]))["state"]
                )
                self.assertEqual(
                    self.snap()["reference"][0]["checksum"], note["checksum"]
                )
        handoff = self.call("handoff", dict(idea=i["id"]))
        self.assertEqual(handoff["workspace"][0]["commit"], v["commit"])
        self.assertEqual(handoff["decisions"][0]["status"], "pending")

    def prepare_roles(self, limit=4, direct=3):
        self.project()
        v = self.variant(self.idea(), "curve")
        r = self.plan(v)
        task = self.enqueue(r, config={"strength": 1.0})
        self.h.models = {"synthetic-a": ["low"], "synthetic-b": ["high"]}
        self.h.agent_adapter = limits.ControlledRoles(self.h.models)
        roles = {
            k: dict(model="synthetic-a", effort="low", direct=d, spawn=d > 0)
            for k, d in zip(capacity.LEVELS, (direct, 2, 0))
        }
        a = dict(
            scope="global", revision=0, changes=dict(roles=roles, descendants=limit)
        )
        self.call(
            "policy.patch",
            dict(a, signature=self.call("policy.preview", a)["signature"]),
        )
        self.task = task["id"]
        return self.spawn()

    def spawn(self, parent=None):
        grant = self.call(
            "run.spawn", dict(task=self.task, parent=parent["id"] if parent else None)
        )
        with self.tx(True) as c:
            r = c.get(grant["id"])
            c.update(r, status="running")
        return grant

    def close_role(self, run):
        with self.tx(True) as c:
            self.h.agent_adapter.close(
                c, run["id"], run["lease"], {"summary": "synthetic"}
            )

    def test_T13_simulated_role_limits(self):
        main = self.prepare_roles()

        def child(n):
            try:
                return self.spawn(main)
            except Problem as exc:
                self.assertEqual(exc.code, "QUOTA_BUSY")
                return None

        with ThreadPoolExecutor(8) as ex:
            children = [x for x in ex.map(child, range(8)) if x]
        self.assertEqual(len(children), 3)
        grand = self.spawn(children[0])
        self.expect("QUOTA_BUSY", lambda: self.spawn(children[1]))
        self.expect("QUOTA_BUSY", lambda: self.spawn(grand))
        self.close_role(children[2])
        extra = self.spawn(children[0])
        self.close_role(children[1])
        self.expect("QUOTA_BUSY", lambda: self.spawn(children[0]))
        self.assertGreater(len(self.snap()["run"]) - 1, 4)
        for r in (grand, extra, children[0], main):
            self.close_role(r)

    def test_T14_simulated_shared_request_pool(self):
        def acquire(who):
            with self.s.tx(True) as db:
                return who, pool.take(db, who)

        with ThreadPoolExecutor(15) as ex:
            first = list(ex.map(acquire, ["app-a"] * 6 + ["app-b"] * 5 + ["app-c"] * 4))
        extra = acquire("app-d")[1]
        self.assertTrue(all(x[1]["state"] == "active" for x in first))
        self.assertEqual(extra["state"], "queued")
        with self.s.tx(True) as db:
            pool.end(db, "app-a", first[0][1]["ref"], False)
            self.assertEqual(pool.counts(db)["unknown"], 1)
            self.assertEqual(pool.poll(db, "app-d", extra["ref"])["state"], "queued")
            pool.end(db, "app-a", first[0][1]["ref"], True)
            self.assertEqual(pool.poll(db, "app-d", extra["ref"])["state"], "active")
            self.assertEqual(pool.poll(db, "app-d", extra["ref"])["state"], "active")
            self.assertEqual(pool.counts(db)["active"], 15)
            for who, req in first + [("app-d", extra)]:
                pool.end(db, who, req["ref"], True)
            self.assertEqual(pool.counts(db)["active"], 0)
            self.assertFalse(pool.counts(db)["global_verified"])

    def test_T15_smooth_patch_and_simulated_model(self):
        root = self.prepare_roles(8, 8)
        children = [self.spawn(root) for _ in range(8)]
        a = dict(
            scope="global",
            revision=1,
            changes=dict(
                descendants=4,
                roles={"child": {"model": "synthetic-b", "effort": "high"}},
            ),
        )
        self.call(
            "policy.patch",
            {**a, "signature": self.call("policy.preview", a)["signature"]},
        )
        self.expect("STALE_REVISION", lambda: self.call("policy.preview", a))
        self.assertEqual(sum(r["status"] == "running" for r in self.snap()["run"]), 9)
        for x in children[:4]:
            self.close_role(x)
        self.expect("QUOTA_BUSY", lambda: self.spawn(root))
        self.close_role(children[4])
        new = self.spawn(root)
        with self.tx(True) as c:
            policy = policies.effective(c)[-1]["effective"]
            a = self.h.agent_adapter
            self.assertEqual(
                a.request(c, new["id"], new["lease"], policy)["state"], "active"
            )
            a.finish_request(
                c,
                new["id"],
                new["lease"],
                dict(model="synthetic-a", effort="low"),
                True,
            )
            self.assertEqual(c.get(new["id"])["status"], "failed")
            bad = children[-1]
            policy["roles"]["child"]["model"] = "unavailable"
            self.expect(
                "CAPABILITY_MISSING",
                lambda: a.request(c, bad["id"], bad["lease"], policy),
            )

    def test_T16_simulated_device_budget(self):
        self.project()
        policy = dict(
            capacity.defaults(), max_memory_mib=2000, max_gpu_hours=0.1, backfill=True
        )
        job = dict(
            id="b",
            approved=True,
            active=True,
            ready=True,
            expires=time.time() + 30,
            memory_mib=1600,
            hours=0.1,
            basis="synthetic",
            created=1,
        )
        queue = [
            dict(job, id="a", approved=False),
            dict(job, id="c", memory_mib=3000),
            dict(job, id="d", hours=None),
            job,
        ]
        self.assertEqual(
            capacity.choose_gpu(queue, 4000, 0.12, policy, time.time())["id"], "b"
        )

        def book(device):
            with self.tx(True) as c:
                try:
                    return limits.reserve_gpu(
                        c, device, job, policy, 4000, "batch", 0.12, enabled=True
                    )
                except Problem as exc:
                    return exc.code

        with ThreadPoolExecutor(2) as ex:
            keys = list(ex.map(book, ["mock0", "mock0"]))
        self.assertEqual(keys.count("QUOTA_BUSY"), 1)
        key = next(k for k in keys if k != "QUOTA_BUSY")
        with self.tx(True) as c:
            self.assertEqual(
                limits.settle_gpu(c, "mock0", "batch", key, False), "unknown"
            )
        self.assertEqual(book("mock0"), "QUOTA_BUSY")
        self.assertEqual(book("mock1"), "NEEDS_APPROVAL")
        with self.tx(True) as c:
            self.assertEqual(
                limits.settle_gpu(c, "mock0", "batch", key, True, 0.1), "closed"
            )
        self.assertFalse(self.h.gpu_enforced)

    def test_T17_retry_and_stop(self):
        self.project()
        i = self.idea()
        v = self.variant(i)
        broken = self.save(v, {"main.py": 'raise RuntimeError("synthetic crash")\n'})
        self.call("control.start")
        r = self.plan(broken, retries=1, repair_files=["main.py"], seconds_budget=15)
        task = self.enqueue(r, config={"strength": 1.0})
        fail = self.finish()["task"][0]
        self.assertEqual((fail["status"], fail["failure"]), ("failed", "crash"))
        repaired = self.save(
            broken, {"main.py": 'print(\'{"metrics":{"score":0.01}}\')\n'}
        )
        self.expect(
            "NEEDS_APPROVAL",
            lambda: self.enqueue(
                r,
                config={"strength": 1.0},
                previous=task["id"],
                repair=repaired["commit"],
            ),
        )
        retry = self.plan(repaired, retry_of=task["id"])
        self.assertEqual(retry["failed_commit"], broken["commit"])
        other = self.enqueue(retry, config={"strength": 1.0})
        results = self.finish()
        self.assertEqual(results["task"][1]["metrics"]["score"], 0.01)
        self.expect(
            "NEEDS_APPROVAL",
            lambda: self.enqueue(
                r,
                config={"strength": 1.0},
                previous=other["id"],
                repair=repaired["commit"],
            ),
        )
        self.expect("NEEDS_APPROVAL", lambda: self.enqueue(r, config={"strength": 2.0}))
        second = self.plan(
            repaired,
            space={"strength": [0.1, 0.2]},
            max_count=2,
            seconds_budget=10,
            target={"metric": "score", "op": ">=", "value": 0.01},
        )
        self.enqueue(second, all=True)
        done = self.finish()["task"]
        self.assertTrue(done[-2]["goal_hit"])
        self.assertEqual(done[-1]["status"], "cancelled")
        self.assertEqual(done[0]["status"], "failed")

    def test_T18_no_approval_by_replay_or_agent(self):
        self.project()
        i = self.idea()
        v = self.variant(i, "curve")
        cap = self.grant(i["id"], ["question.ask", "context.get"])
        q = self.call(
            "question.ask",
            dict(idea=i["id"], title="测试问题", context="测试背景"),
            auth=cap,
        )
        self.expect("SCOPE_DENIED", lambda: self.dec(q, "approve"))
        self.dec(q, "answer", note="仅答复")
        self.call("round.propose", demo.fixture_round(v))
        d = self.snap()["decision"][-1]
        data = dict(
            id=d["id"], signature=d["signature"], revision=1, decision="approve"
        )
        self.expect("SCOPE_DENIED", lambda: self.call("decision.apply", data, auth=cap))
        self.expect(
            "SCOPE_DENIED",
            lambda: self.call("decision.apply", dict(data, decision="answer")),
        )
        once = self.call("decision.apply", data, "signed-decision")
        self.assertEqual(once, self.call("decision.apply", data, "signed-decision"))
        self.expect(
            "CONFLICT",
            lambda: self.call(
                "decision.apply", dict(data, decision="reject"), "signed-decision"
            ),
        )
        self.call("grant.revoke", dict(target_actor=cap["actor"]))
        self.expect(
            "AUTH_REQUIRED",
            lambda: self.call("context.get", dict(idea=i["id"]), auth=cap),
        )
        r = self.snap()["round"][0]
        self.enqueue(r, config={"strength": 1.0})
        self.call("round.revoke", dict(id=r["id"], revision=r["revision"]))
        self.call("control.start")
        self.h.tick()
        self.assertEqual(self.snap()["task"][0]["status"], "cancelled")
        self.assertFalse(self.h.processes)

    def test_T19_interaction_and_isolated_batch(self):
        self.project()
        v = self.variant(self.idea(), "curve")
        r = self.plan(v)
        self.enqueue(r, all=True)
        self.h.tick()
        self.assertEqual(self.snap()["task"][0]["status"], "queued")
        self.call("control.start")
        self.h.tick()
        self.call("control.end")
        self.assertEqual(self.finish()["task"][0]["status"], "cancelled")
        b = self.plan(v)
        tasks = self.enqueue(b, all=True)["tasks"]
        args = dict(
            tasks=[x["id"] for x in tasks],
            seconds_budget=5,
            expires=time.time() + 10,
            timezone="UTC",
            on_stop="save_cancel",
            retries=0,
        )
        scope = self.call("batch.preview", args)
        self.call(
            "batch.start", dict(args, signature=scope["signature"], confirmed=True)
        )
        out = self.finish()
        self.assertEqual(out["task"][-1]["status"], "succeeded")
        self.assertEqual(out["batch"][0]["status"], "ended")
        self.assertEqual(out["report"][0]["final"], True)
        self.assertEqual(out["control_until"], 0)
        changed = self.save(v, {"extra.py": "print(42)"})
        r3 = self.plan(changed)
        t3 = self.enqueue(r3, all=True)["tasks"][0]
        self.expect(
            "CAPABILITY_MISSING",
            lambda: self.call("batch.preview", dict(args, tasks=[t3["id"]])),
        )

    def test_T20_reconcile_before_and_after_start(self):
        self.project()
        i = self.idea()
        v = self.variant(i)
        v = self.save(
            v,
            {
                "main.py": 'import time\ntime.sleep(.30)\nprint(\'{"metrics":{"count":1}}\')\n'
            },
        )
        self.call("control.start")
        r = self.plan(v)
        t = self.enqueue(r, all=True)["tasks"][0]
        self.h.tick()
        self.until(lambda s: s["task"][0]["status"] == "running")
        processes = self.h.processes
        independent = subprocess.Popen(
            [os.sys.executable, "-B", "-c", "import time;time.sleep(3)"],
            start_new_session=os.name!="nt",
        )
        try:
            self.h = engine.Hub(self.s, RESOURCES, True)
            if os.name!="nt":
                self.h.worker_file = WORKER
            self.h.tick()
            processes[t["id"]].wait(6)
            self.assertEqual(self.finish()["task"][0]["metrics"], {"count": 1})
            self.assertIsNone(independent.poll())
            self.assertEqual(
                self.call("trace.search", dict(topic="worker.spawned"))[
                    "items"
                ].__len__(),
                1,
            )
            self.assertEqual(len(self.h.processes), 0)
            third = self.plan(v)
            tid = self.enqueue(third, all=True)["tasks"][0]["id"]
            with self.tx(True) as c:
                t = c.get(tid)
                c.update(
                    t,
                    status="leased",
                    lease="synthetic-unknown",
                    leased=time.time() - 10,
                )
            self.h.tick()
            self.assertEqual(self.snap()["task"][-1]["status"], "unknown")
            self.assertIsNone(independent.poll())
        finally:
            if independent.poll() is None:
                independent.terminate()
            independent.wait(3)

    def test_T21_paths_auth_and_restore(self):
        self.project(True)
        s = self.snap()
        v = s["variant"][0]
        self.expect(
            "SCOPE_DENIED",
            lambda: self.h.command(
                self.user,
                {"action": "project.summary", "project": self.p, "actor": "root"},
            ),
        )
        with self.assertRaises(ValueError):
            self.save(v, {"../main.py": "print(1)"})
        self.expect(
            "UNSAFE_FILE", lambda: self.save(v, {"secrets.env": "password=demo-marker"})
        )
        self.assertNotIn(
            "demo-marker", safety.scrub("Authorization: Bearer demo-marker")
        )
        self.assertNotIn("private", safety.scrub("https://internal.invalid/private"))
        self.call(
            "asset.register",
            dict(
                name="algorithm fixture",
                type="code",
                variant=v["id"],
                commit=v["commit"],
                location="curve.py",
            ),
        )
        with self.tx() as c:
            path = c.repo.root / "assets"
            (path / "external.bin").write_bytes(b"0" * 500)
            (path / "cross").symlink_to(c.repo.original)
            with self.assertRaises(ValueError):
                safety.contained(path, "cross/main.py")
            (path / "cross").unlink()
        self.call(
            "asset.register",
            dict(name="referenced blob", type="data", location="external.bin"),
        )
        self.integrate(s["work"][0])
        self.call("report.save")
        archive = self.tmp / "snapshot.zip"
        snap = backup.snapshot(self.s, archive, 100)
        s2 = self.snap()
        dest = self.tmp / "restored"
        self.expect(
            "INVALID", lambda: backup.restore(archive, dest, "0" * 64, 80 << 20)
        )
        data = backup.restore(archive, dest, snap["sha256"], 80 << 20)
        self.assertTrue(data["paused"])
        self.assertEqual(len(data["external"]), 1)
        self.assertEqual(data["counts"]["events"], s2["cursor"])
        self.assertEqual(data["counts"]["asset"], 2)
        self.assertEqual(data["counts"]["decision"], len(s2["decision"]))
        restored = storage.Store(dest, 80 << 20, SCHEMA)
        site = engine.Hub(restored, RESOURCES, True)
        self.assertTrue(site.snapshot(self.user, self.p)["project"]["paused"])

    def test_T22_manual_agent_roles(self):
        self.project()
        client = self.grant(None, ["idea.propose"])
        child = self.call(
            "idea.propose",
            dict(
                name="桌面交接样例",
                goal="合成样本",
                paragraphs=["原文第一段", "原文第二段"],
                guidance="优先看曲率",
                constraints="不改真值",
            ),
            auth=client,
        )
        d = self.snap()["decision"][-1]
        self.dec(d)
        idea = self.snap()["idea"][0]
        self.assertEqual(len(idea["paragraphs"]), 2)
        self.assertEqual(idea["status"], "active")
        v1 = self.variant(idea, "curve")
        v2 = self.variant(idea, "edge")
        self.assertNotEqual(v1["path"], v2["path"])
        agent = self.grant(idea["id"], ["question.ask", "context.get"])
        self.call(
            "question.ask",
            dict(idea=idea["id"], title="选择", context="如何评价"),
            auth=agent,
        )
        manager = self.grant(
            idea["id"], ["project.summary", "context.get"], role="manager"
        )
        self.assertEqual(self.call("project.summary", auth=manager)["ideas"], 1)
        memory = self.grant(idea["id"], ["memory.add"], role="memory")
        self.call(
            "memory.add",
            dict(
                idea=idea["id"],
                category="summary",
                text="已收到原文",
                sources=[idea["id"]],
            ),
            auth=memory,
        )
        self.expect(
            "SCOPE_DENIED",
            lambda: self.call(
                "variant.save",
                dict(
                    id=v1["id"],
                    revision=v1["revision"],
                    changes={"m.py": "x=1"},
                    reason="refused",
                ),
                auth=memory,
            ),
        )
        review = self.grant(idea["id"], ["memory.add"], role="review")
        self.call(
            "memory.add",
            dict(
                idea=idea["id"],
                category="review",
                text="需补独立数据对照",
                sources=[idea["id"]],
            ),
            auth=review,
        )
        self.assertEqual(self.snap()["idea"][0]["paragraphs"], child["paragraphs"])

    def test_T08_order(self):
        from server import sample

        self.project()
        origin = self.snap()["project"]["base"]
        with self.tx() as c:
            original = c.repo.read(origin, "main.py").decode()
            for order, expected, mae in [
                (["edge", "spike"], 0, 0.0616667),
                (["spike", "edge"], 3, 0.0356667),
            ]:
                dest = self.tmp / uid("isolated")
                c.repo.export(origin, dest)
                (dest / "main.py").write_text(
                    sample.compose(original, order), encoding="utf8"
                )
                for name in order:
                    shutil.copy(RESOURCES / "fixtures/modules" / (name + ".py"), dest)

                def run(omit):
                    if os.name=="nt":
                        from server.win_host import classic_verify
                        done=classic_verify(dest,self.h.cpu_runtime,["main.py","--skip",omit])
                        self.assertEqual(done.returncode,0,done.stderr)
                        return json.loads(done.stdout)
                    return json.loads(
                        subprocess.check_output(
                            worker.sandbox(dest, ["main.py", "--skip", omit], 5)
                        )
                    )

                full, off = run(""), run("spike")
                self.assertEqual(full["metrics"]["z_mae"], mae)
                self.assertEqual(
                    sum(x != y for x, y in zip(full["points"], off["points"])), expected
                )

    def test_T02_edit_grant_exclusive(self):
        self.project()
        i = self.idea()
        v = self.variant(i)
        a = self.grant(i["id"], ["variant.save", "variant.diff"], variant=v["id"])
        self.expect(
            "CONFLICT", lambda: self.grant(i["id"], ["variant.save"], variant=v["id"])
        )
        self.expect("CONFLICT", lambda: self.save(v, {"a.py": "# owner"}))
        saved = self.call(
            "variant.save",
            dict(
                id=v["id"],
                revision=v["revision"],
                changes={"a.py": "# agent"},
                reason="author",
            ),
            auth=a,
        )
        self.assertNotEqual(v["commit"], saved["commit"])
        other = self.variant(i)
        self.expect(
            "SCOPE_DENIED",
            lambda: self.call("variant.diff", {"id": other["id"]}, auth=a),
        )
        self.call("grant.revoke", dict(target_actor=a["actor"]))
        self.save(saved, {"a.py": "# owner again"})

    def test_T18_expiry_and_new_scope(self):
        self.project()
        i = self.idea()
        auth = self.grant(i["id"], ["question.ask"])
        q = self.call(
            "question.ask", dict(idea=i["id"], context="question", title="q"), auth=auth
        )
        with self.tx(True) as c:
            c.db.execute("UPDATE authorities SET expires=0")
            changed = c.update(c.get(q["id"]), expires=time.time() - 1)
        self.expect(
            "AUTH_REQUIRED",
            lambda: self.call(
                "question.ask",
                dict(idea=i["id"], context="question", title="q"),
                auth=auth,
            ),
        )
        self.expect(
            "STALE_REVISION", lambda: self.dec(changed, "answer", note="too late")
        )

    def test_T21_http_authority(self):
        from http.client import HTTPConnection

        from server import http

        p = self.project()
        server = http.LocalHTTP(self.h, 0, self.tmp)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        headers = {
            "Origin": server.origin,
            "X-RH-Local": "1",
            "Content-Type": "application/json",
        }

        def req(path, data=None, h=None):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
            try:
                conn.request(
                    "POST" if data is not None else "GET",
                    path,
                    json.dumps(data).encode() if data is not None else None,
                    h or headers,
                )
                result = conn.getresponse()
                return (
                    result.status,
                    json.loads(result.read()),
                    result.getheader("Set-Cookie"),
                )
            finally:
                conn.close()

        try:
            self.assertEqual(req("/api/state")[0], 401)
            self.assertEqual(
                req("/health", None, {"Host": f"localhost:{server.server_port}"})[0],
                403,
            )
            ticket = server.ticket()
            ok, _, cookie = req("/api/login", {"ticket": ticket})
            self.assertEqual(ok, 200)
            self.assertTrue(
                cookie.startswith("RHSession_v2_" + str(server.server_port) + "=")
            )
            headers["Cookie"] = cookie.split(";")[0]
            self.assertEqual(req("/api/login", {"ticket": ticket})[0], 401)
            self.assertEqual(req("/api/state")[0], 200)
            self.assertEqual(
                req("/api/state", None, {**headers, "Host": "elsewhere.invalid"})[0],
                403,
            )
            request = {"action": "project.summary", "project": p["id"]}
            self.assertEqual(
                req(
                    "/api/command",
                    request,
                    {**headers, "Origin": "https://example.invalid"},
                )[0],
                403,
            )
            self.assertEqual(req("/api/command", dict(request, actor="fake"))[0], 403)
            self.assertEqual(req("/api/command", request)[0], 200)
        finally:
            server.closing.set()
            server.shutdown()
            server.server_close()
            thread.join(2)

    def test_localhost_session(self):
        from http.client import HTTPConnection
        from server.http import LocalHTTP

        self.project()
        server = LocalHTTP(self.h, 0, self.tmp, localhost=True)
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        headers = {
            "Host": server.local_host,
            "Origin": "http://" + server.local_host,
            "Content-Type": "application/json",
            "X-RH-Local": "1",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
        }

        def call(path="/api/local-session", post=True, **overrides):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=4)
            try:
                h = {k: v for k, v in {**headers, **overrides}.items() if v is not None}
                conn.request(
                    "POST" if post else "GET", path, b"{}" if post else None, h
                )
                r = conn.getresponse()
                r.read()
                return r.status, r.getheader("Set-Cookie")
            finally:
                conn.close()

        try:
            self.assertEqual(call("/api/state", False)[0], 401)
            for override in [
                {"Host": server.host, "Origin": server.origin},
                {"Origin": server.origin},
                {"Origin": None},
                {"Origin": "http://localhost:9999"},
                {"Host": "localhost.example.com:18327"},
                {"Sec-Fetch-Site": "cross-site"},
                {"Sec-Fetch-Site": None},
                {"X-RH-Local": None},
                {"Sec-Fetch-Dest": "iframe"},
                {"Authorization": "Bearer test"},
            ]:
                self.assertEqual(call(**override)[0], 403, override)
            status, value = call()
            self.assertEqual(status, 200)
            self.assertIn("HttpOnly", value)
            self.assertIn("SameSite=Strict", value)
            headers["Cookie"] = value.split(";")[0]
            self.assertEqual(call(), (200, None))
            self.assertEqual(call("/api/state", False)[0], 200)
            self.assertEqual(
                call("/api/state", False, Host=server.host, Origin=server.origin)[0],
                401,
            )
            with server.serial_lock:
                next(iter(server.sessions.values()))["until"] = 0
            self.assertEqual(call("/api/state", False)[0], 401)
            self.assertNotEqual(call()[1], value)
        finally:
            server.closing.set()
            server.shutdown()
            server.server_close()
            t.join(2)

    def test_T08_generic_independent_files(self):
        self.project(empty=True)
        i = self.idea("合成数列")
        x = self.variant(i)
        y = self.variant(self.idea("另一个算子"))
        main = """import json,sys
from pathlib import Path
import alpha,beta
points=json.loads(Path("data.json").read_text())
used=[]
for f in (alpha,beta):
    if f.__name__ not in sys.argv:
        points=f.run(points)
        used.append(f.__name__)
print(json.dumps(dict(metrics={"sum":sum(points)},modules=used,result=points)))
"""
        one = self.save(
            x,
            {
                "main.py": main,
                "alpha.py": "def run(xs):return [x+2 for x in xs]\n",
                "test_a.py": 'import alpha,json;print(json.dumps({"ok":alpha.run([1])==[3]}))',
                "data.json": "[2,3]",
                "excluded.py": 'raise RuntimeError("not selected")',
            },
        )
        two = self.save(
            y,
            {
                "beta.py": "def run(xs):return [x*3 for x in xs]\n",
                "test_b.py": 'import beta,json;print(json.dumps({"ok":beta.run([4])==[12]}))',
            },
        )
        items = [
            dict(
                name=name,
                variant=v["id"],
                idea=v["idea"],
                commit=v["commit"],
                files=files,
                unit=[unit],
                ablation=["main.py", "--skip", name],
                requires=needs,
                interfaces={"vector": "2-int"},
            )
            for name, v, files, unit, needs in [
                (
                    "alpha",
                    one,
                    ["main.py", "alpha.py", "test_a.py", "data.json"],
                    "test_a.py",
                    [],
                ),
                ("beta", two, ["beta.py", "test_b.py"], "test_b.py", ["alpha"]),
            ]
        ]
        args = dict(
            name="new sequence",
            goal="frozen outputs",
            items=items,
            command=["main.py"],
            expected={
                "metrics": {"sum": 27},
                "modules": ["alpha", "beta"],
                "result": [12, 15],
            },
            dependencies="Python 3.12 standard library",
            data="data.json",
        )
        before = self.call("work.plan", args)
        self.assertEqual(before["conflicts"], [])
        w = self.integrate(before)
        self.assertEqual(w["status"], "runnable", w["receipt"])
        self.assertFalse((self.s.root / w["path"] / "excluded.py").exists())
        items[1]["interfaces"]["vector"] = "3-float"
        incompatible = self.call("work.plan", args)
        self.assertEqual(incompatible["status"], "conflict")

    def test_T14_local_stream_fixture(self):
        import threading
        from http.client import HTTPConnection
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        allowed = [threading.Event() for _ in range(16)]
        entered = [threading.Event() for _ in range(16)]

        class Stream(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                number = int(self.path[1:])
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                self.wfile.write(b"data: open\n\n")
                self.wfile.flush()
                entered[number].set()
                allowed[number].wait(8)
                self.wfile.write(b"data: end\n\n")

        class Local(ThreadingHTTPServer):
            request_queue_size = 32

        server = Local(("127.0.0.1", 0), Stream)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def model(n):
            client = "A" if n < 6 else "B" if n < 11 else "C"
            with self.s.tx(True) as db:
                req = pool.take(db, client)
            limit = time.monotonic() + 7
            while req["state"] == "queued" and time.monotonic() < limit:
                time.sleep(0.02)
                with self.s.tx(True) as db:
                    req = pool.poll(db, client, req["ref"])
            self.assertEqual(req["state"], "active")
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=9)
            confirmed = False
            try:
                conn.request("GET", "/" + str(n))
                confirmed = b"data: end" in conn.getresponse().read()
            finally:
                conn.close()
                with self.s.tx(True) as db:
                    pool.end(db, client, req["ref"], confirmed)
            return confirmed

        try:
            with ThreadPoolExecutor(16) as ex:
                jobs = [ex.submit(model, n) for n in range(15)]
                try:
                    self.assertTrue(all(e.wait(3) for e in entered[:15]))
                    jobs.append(ex.submit(model, 15))
                    self.assertFalse(entered[15].wait(0.15))
                    with self.s.tx() as db:
                        self.assertEqual(pool.counts(db)["queued"], 1)
                    allowed[0].set()
                    self.assertTrue(entered[15].wait(2))
                finally:
                    for ch in allowed:
                        ch.set()
                self.assertTrue(all(x.result() for x in jobs))
        finally:
            for ch in allowed:
                ch.set()
            server.shutdown()
            server.server_close()
            thread.join(1)

    def test_T10_pair_code_and_one_time_receipt(self):
        from server import pairing

        p = self.project()
        reg = pairing.Pairing()
        password = secrets.token_hex(24)
        view = reg.begin("mock-bridge", storage.secure_hash(password), "idea.propose")
        self.assertEqual(reg.status(view["id"], password)["state"], "pending")
        req = dict(
            id=view["id"],
            code=view["code"],
            confirmed=True,
            project=p["id"],
            minutes=1,
            actions=["idea.propose"],
            request_id="pair-request",
        )
        self.expect("AUTH_REQUIRED", lambda: reg.status(view["id"], "wrong"))
        self.expect("SCOPE_DENIED", lambda: reg.answer(self.h, {"role": "agent"}, req))
        reg.answer(self.h, self.user, req)
        claim = reg.status(view["id"], password)
        self.expect("AUTH_REQUIRED", lambda: reg.status(view["id"], password))
        key = claim["access_once"]
        self.expect(
            "SCOPE_DENIED",
            lambda: engine.authenticate_agent(self.s, key, "other-thread"),
        )
        who = engine.authenticate_agent(self.s, key, "mock-bridge")
        result = self.call(
            "idea.propose", dict(name="a", goal="b", paragraphs=["a", "b"]), auth=who
        )
        self.assertEqual(result["status"], "pending")
        with self.tx() as c:
            self.assertNotIn(
                key,
                "".join(
                    x["result"] for x in c.db.execute("SELECT result FROM receipts")
                ),
            )
        self.assertNotIn(key, rules.serial(self.snap()))
