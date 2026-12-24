"""独立临时库。GPU 时间为模拟时间；CPU 使用原隔离执行器。"""

import time
from unittest.mock import patch
from server import autonomy, demo, load_guard, meter, validation_gpu as gpu
from server.reviews import wake
from server.t3_bridge import T3
from server.engine import Hub


class ValidationCases:
    def test_V16_choice_and_wake(self):
        from server import t3_socket, t3_wake
        from unittest.mock import Mock

        self.autonomous_fixture()
        self.h.t3 = T3("/unused", self.tmp / "workspace", 1111)
        key = self.local_bind(dict(id=self.i))
        v = self.variant(dict(id=self.i, revision=1))
        packet = t3_socket.execute(
            self.h,
            dict(
                op="research",
                key=key,
                args=dict(
                    action="round.propose",
                    params=demo.fixture_round(v, strengths=[1.0]),
                ),
            ),
        )
        r = packet["data"]
        for _ in range(2):
            same = t3_socket.execute(
                self.h,
                dict(
                    op="choices",
                    key=key,
                    args=dict(round=r["id"], revision=r["revision"], selected=[1]),
                ),
            )
            self.assertTrue(same["data"]["reused"])
        self.assertEqual(len(self.finish()["task"]), 1)
        self.assertEqual(len(self.snap()["wake"]), 1)
        tid = self.snap()["binding"][0]["thread"]

        def reply(*args, **kw):
            if args[1] == "show":
                return dict(
                    thread=dict(
                        threadId=tid,
                        archived=False,
                        providerInstanceId="codex",
                        runtimeMode="approval-required",
                        status="idle",
                        model="synthetic",
                    )
                )
            return dict(status="completed", threadId=tid)

        self.h.t3.cli = Mock(side_effect=reply)
        for _ in range(2):
            t3_wake.service_events(self.h, self.h.t3)
        self.assertEqual(self.h.t3.cli.call_count, 2)
        self.assertEqual(self.snap()["wake"][0]["status"], "delivered")

    def test_V17_no_cleanup_on_delivery(self):
        from reconstruct import reconstruction_output
        from tests.reconstruction_cases import CLOUD

        self.autonomous_fixture()
        first = self._version(idea=self.i)
        for v in (first, self._version(first)):
            with reconstruction_output(self._output(v)) as root:
                (root / "scene.ply").write_bytes(CLOUD)
            self.h.reconstruction_tick()
        self.assertFalse(self.snap()["decision"])
        self.assertTrue((self._output(first) / "scene.ply").exists())
        updated = self._result(v)
        self.call(
            "reconstruction.review",
            dict(id=v["id"], revision=updated["revision"], request_cleanup=True),
        )
        self.assertEqual(len(self.snap()["decision"]), 1)
        self.assertTrue((self._output(first) / "scene.ply").exists())

    def test_V18_disk_pause(self):
        from server import local_imports

        self.local_setup()
        self.s.autonomous = True
        with patch.object(self.s, "limit", 1):
            req = self.local_request()
            self.assertEqual(req["status"], "space_wait")
            self.assertFalse(
                [d for d in self.snap()["decision"] if d["type"] == "local_import"]
            )
        local_imports.tick(self.h)
        self.assertEqual(
            self.local_tool("read", import_id=req["import_id"])["status"], "ready"
        )

    def test_V19_timeout_and_no_improvement(self):
        self.autonomous_fixture()
        v = self.save(
            self.variant(dict(id=self.i, revision=1)),
            {"main.py": "import time; time.sleep(4)"},
        )
        self.propose(v, timeout=1)
        self.assertEqual(self.finish()["task"][0]["failure"], "timeout")
        v = self.variant(dict(id=self.i, revision=1))
        for n in range(6):
            self.h.load["at"] = time.time()
            self.propose(
                v,
                purpose="optimization",
                target=dict(metric="z_mae", op="<=", value=-1),
                seed=n,
            )
            self.finish()
        result = self.propose(
            v,
            purpose="optimization",
            target=dict(metric="z_mae", op="<=", value=-1),
            seed=10,
        )
        self.assertEqual(result["status"], "paused")
        self.assertEqual(
            self.propose(v, purpose="baseline", seed=10)["status"], "authorized"
        )

    def test_V20_direction(self):
        self.autonomous_fixture()
        v = self.variant(dict(id=self.i, revision=1))
        change = dict(
            idea=self.i, revision=1, changes=dict(goal="新问题"), why="验证硬要求"
        )
        d = self.call("direction.request", change)
        self.assertEqual(self.call("direction.request", change)["id"], d["id"])
        self.propose(v)
        self.assertNotEqual(self.snap()["idea"][0]["goal"], "新问题")
        self.dec(d)
        self.assertEqual(self.snap()["idea"][0]["goal"], "新问题")
        self.assertEqual(self.snap()["task"][0]["status"], "cancelled")

    def test_V21_volume_space_and_reserve(self):
        from server.disk_policy import parse_limit, available
        from types import SimpleNamespace

        reserve = 50 << 30
        with patch(
            "server.disk_policy.os.statvfs",
            return_value=SimpleNamespace(f_bavail=854, f_frsize=1 << 30),
        ):
            host = dict(disk_drive="E:", disk_free=620 << 30)
            self.assertEqual(
                available(self.tmp, parse_limit("auto"), 100 << 30, reserve, host)[
                    "remaining"
                ],
                570 << 30,
            )
            self.assertEqual(
                available(self.tmp, parse_limit("512000"), 100 << 30, reserve, host)[
                    "remaining"
                ],
                400 << 30,
            )
            self.assertEqual(
                available(self.tmp, None, 0, reserve, dict(disk_free=40 << 30))[
                    "remaining"
                ],
                0,
            )
        with patch(
            "server.disk_policy.os.statvfs",
            return_value=SimpleNamespace(f_bavail=80, f_frsize=1 << 30),
        ):
            self.assertEqual(
                available(self.tmp, None, 0, reserve, host)["remaining"], 30 << 30
            )

    def autonomous_fixture(self):
        self.project()
        self.s.autonomous = True
        self.h.load = dict(
            at=time.time(),
            scopes=[dict(scope="synthetic", cpu=10, memory=10, cpus=16, ram_mib=16384)],
        )
        self.i = self.idea()["id"]
        self.j = self.idea("另一方向")["id"]

    def propose(self, v, **kw):
        args = demo.fixture_round(v, strengths=[1.0])
        args.update(kw)
        return self.call("round.propose", args)

    def test_V01_cpu_check(self):
        self.autonomous_fixture()
        v = self.variant(dict(id=self.i, revision=1))
        self.assertTrue((self.h.resources / "fixtures/original/main.py").is_file())
        self.propose(v, purpose="check", name="D5-00")
        s = self.finish()
        self.assertEqual(s["task"][0]["status"], "succeeded", s["task"][0]["reason"])
        self.assertEqual(s["round"][0]["status"], "authorized")
        self.assertFalse(s["decision"] or s["delivery"])

    def test_V02_cpu_20_across_days(self):
        self.autonomous_fixture()
        v = self.variant(dict(id=self.i, revision=1))
        for n in range(20):
            with patch(
                "server.autonomy.now", return_value=f"2026-12-{20 + n // 10}T00:00:00Z"
            ):
                self.call(
                    "validation.record",
                    dict(idea=self.i, kind="stage", stage=str(n // 5), text="继续"),
                )
            self.propose(v, stage=str(n // 5), seed=n)
            self.h.load["at"] = time.time()
            s = self.finish()
            self.assertEqual(s["task"][-1]["status"], "succeeded")
        self.assertEqual(len(s["task"]), 20)
        self.assertFalse(s["decision"])

    def test_V03_replay(self):
        self.autonomous_fixture()
        v = self.variant(dict(id=self.i, revision=1))
        r = self.propose(v)
        self.assertTrue(self.propose(v, name="重选")["reused"])
        self.assertTrue(self.enqueue(r, all=True)["reused"])
        self.propose(v, seed=55)
        self.assertEqual(len(self.finish()["task"]), 2)
        self.assertFalse(self.snap()["decision"])

    def test_V04_limits(self):
        self.autonomous_fixture()
        for k in ("cpu", "memory"):
            x = self.h.load["scopes"][0]
            x[k] = 79
            self.assertFalse(load_guard.limit(self.h.load))
            x[k] = 80
            self.assertTrue(load_guard.limit(self.h.load))
            self.assertEqual(
                bool(load_guard.limit(self.h.load, running=True)), k == "memory"
            )
            x[k] = 20
        self.assertFalse(load_guard.limit(self.h.load))
        for i in (self.i, self.j):
            self.propose(self.variant(dict(id=i, revision=1)))
        x["cpu"] = 80
        self.h.tick()
        self.assertEqual([t["status"] for t in self.snap()["task"]], ["queued"] * 2)
        x["cpu"] = 20
        self.assertTrue(all(t["status"] == "succeeded" for t in self.finish()["task"]))

    def test_V22_host_cpu_unlimited(self):
        self.autonomous_fixture()
        v = self.variant(dict(id=self.i, revision=1))
        v = self.save(
            v,
            {
                "main.py": "import json,time;time.sleep(1); print(json.dumps({'metrics': {'ok':1}}))"
            },
        )
        for n in range(9):
            self.propose(v, seed=n)
        reading = self.h.load["scopes"][0]
        reading["cpu"] = 79.9
        self.h.load["at"] = time.time()
        self.h.tick()
        self.assertEqual(sum(t["status"] == "leased" for t in self.snap()["task"]), 9)
        reading["cpu"] = 86
        self.propose(v, seed=20)
        self.h.tick()
        self.assertEqual(self.snap()["task"][-1]["status"], "queued")
        self.until(lambda s: all(t["status"] == "succeeded" for t in s["task"][:-1]))
        reading["cpu"] = 20
        self.h.load["at"] = time.time()
        self.assertEqual(self.finish()["task"][-1]["status"], "succeeded")

    def test_V05_failure_limit(self):
        self.autonomous_fixture()
        v = self.save(
            self.variant(dict(id=self.i, revision=1)),
            {"main.py": "raise RuntimeError('synthetic')"},
        )
        a = demo.fixture_round(v, strengths=[1.0])
        a.pop("timeout")
        a.pop("seconds_budget")
        for n in range(4):
            r = self.call("round.propose", a)
            self.assertEqual(r["timeout"], 7200)
            t = self.finish()["task"][-1]
            self.assertEqual(t["status"], "failed")
            a["retry_of"] = t["id"]
        self.assertEqual(self.call("round.propose", a)["status"], "paused")
        self.assertEqual(len(self.snap()["task"]), 4)
        self.assertTrue(self.snap()["notifications"])
        self.assertFalse(self.snap()["decision"])

    def test_V06_budgets_and_wake(self):
        self.autonomous_fixture()
        for k in ("cpu", "gpu", "disk", "api"):
            self.call(
                "validation.record",
                dict(
                    idea=self.i,
                    kind="budget",
                    resource=k,
                    amount=200000000000,
                    reason="验证",
                ),
            )
        self.h.t3 = T3("/unused", self.tmp / "workspace", 1111)
        self.local_bind(dict(id=self.i))
        with self.tx(True) as c:
            for _ in range(2):
                wake(c, self.i, 42, self.i, "analyse")
            self.assertEqual(len(c.items("wake", event=42)), 1)
            self.assertIsNone(c.items("allocation", resource="api")[0]["amount"])
            self.assertEqual(meter.account(c, self.i)["total"], 8)
            self.assertEqual(len(c.items("notice")), 4)
            self.assertFalse(c.items("decision", status="pending"))

    def test_V07_release_first(self):
        self.autonomous_fixture()
        with self.tx(True) as c:
            a = gpu.enqueue(c, self.i, 10800, stamp="1")
            gpu.dispatch(self.h, c.db, 0)
            gpu.enqueue(c, self.i, 60, stamp="2")
            b = gpu.enqueue(c, self.j, 60, stamp="3")
            for at in (600, 3600, 7200, 10800):
                gpu.advance(c, a["id"], at, checkpoint=str(at))
                self.assertFalse(gpu.dispatch(self.h, c.db, at))
            gpu.advance(c, a["id"], 10800, released=True)
            self.assertEqual(gpu.dispatch(self.h, c.db, 10800)[0]["id"], b["id"])
            self.assertEqual(meter.account(c, self.j, True)["used"], 0)

    def test_GPU_lock_separates_groups_and_training(self):
        from server import gpu_live, rules

        path = self.tmp / "cuda.lock"
        with gpu_live.device_lock(path, "group1"), gpu_live.device_lock(path, "group1"):
            with self.assertRaises(BlockingIOError), gpu_live.device_lock(path):
                pass
            with self.assertRaises(rules.Problem), gpu_live.device_lock(path, "other"):
                pass
        with gpu_live.device_lock(path):
            with (
                self.assertRaises(BlockingIOError),
                gpu_live.device_lock(path, "group1"),
            ):
                pass

    def test_GPU_share_limits_and_memory(self):
        from server import gpu_live as live, rules

        self.h.gpu_profile = dict(uuid="card")
        job = dict(
            idea="A",
            uuid="card",
            status="running",
            baseline=16000,
            cohort="g",
            memory_mib=4096,
        )
        plan = dict(purpose="evaluation", memory_mib=8192)
        self.assertTrue(live.can_join(self.h, [job, job], job, plan))
        self.assertFalse(live.can_join(self.h, [job] * 3, job, plan))
        self.assertFalse(live.shareable(self.h, job, dict(plan, memory_mib=8193)))
        self.assertFalse(live.shareable(self.h, dict(job, extension="d"), plan))
        for purpose in ("training", "finetune", "validation", "optimization"):
            self.assertFalse(
                live.can_join(self.h, [job], job, dict(plan, purpose=purpose))
            )
        with (
            patch.object(
                live, "query", return_value=dict(uuid="card", free=13000)
            ) as probe,
            patch.object(live, "peer_child", return_value={"pid": 33}),
            patch.object(live, "known_handles", return_value=True),
        ):
            self.assertEqual(live.capacity(self.h, None, [job, job])[0], 5760)
            probe.return_value["free"] = 1000
            self.assertEqual(live.capacity(self.h, None, [job])[0], 1000)
            for status in ("unknown", "releasing", "reserved"):
                with self.assertRaises(rules.Problem):
                    live.capacity(self.h, None, [dict(job, status=status)])
            with self.assertRaises(rules.Problem):
                live.capacity(self.h, None, [dict(job, cohort=None)])

    def test_GPU_no_backfill_ahead_of_exclusive(self):
        from server import gpu_live as live

        self.autonomous_fixture()
        self.h.gpu_profile = dict(key="ok", uuid="card", name="test", total=32000)
        v = self.variant(dict(id=self.i, revision=1))
        train = self.propose(
            v, device="gpu", purpose="training", memory_mib=12000, checkpoint_mib=2
        )
        self.propose(
            v, device="gpu", purpose="inference", memory_mib=4096, checkpoint_mib=2
        )
        with (
            self.tx(True) as c,
            patch.object(live, "capacity", return_value=(9000, None, [])) as capacity,
        ):
            self.assertIsNone(live.select(self.h, c.db))
            capacity.return_value = (25000, None, [])
            self.assertEqual(live.select(self.h, c.db), train["task_ids"][0])

    def test_GPU_shared_ledger_and_deadlines(self):
        from server import gpu_live as live

        self.autonomous_fixture()
        job = dict(
            idea=self.i,
            uuid="card",
            status="running",
            cohort="g",
            simulated=False,
            round="r",
            charged=5,
            clock_start=100,
            elapsed=5,
            seconds=12,
            reserved=7,
        )
        second = dict(job, clock_start=103, elapsed=2, charged=2, seconds=6, reserved=4)
        self.assertEqual(meter.gpu_usage([job, second]), (5, 7))
        self.assertEqual(meter.gpu_usage([job, dict(second, idea=self.j)]), (7, 11))
        self.assertEqual(meter.gpu_usage([job, dict(second, uuid="other")]), (7, 11))
        ended = dict(job, status="closed", reserved=0)
        self.assertEqual(
            meter.gpu_usage([ended, dict(ended, clock_start=103.25)]), (9, 0)
        )
        self.assertEqual(
            meter.gpu_usage([ended, dict(ended, clock_start=120)]), (10, 0)
        )
        with self.tx(True) as c:
            c.create(
                "probe",
                dict(idea=self.i, simulated=False, status="closed", charged=28800 - 12),
            )
            c.create("gpu_job", job)
            c.create("gpu_job", second)
            usage = meter.account(c, self.i)
            self.assertEqual(usage["remaining"], 0)
            self.assertEqual(round(usage["reserved"] * 3600), 7)
            t = dict(idea=self.i, timeout=60)
            r = dict(id="r", gpu_seconds=10)
            self.assertEqual(live.allowance(c, t, r, at=106), 4)
            self.assertEqual(live.allowance(c, t, dict(r, id="new"), at=106), 6)
            self.assertEqual(live.allowance(c, t, r, at=112), 0)

    def test_GPU_unverified_peer_or_release(self):
        from server import gpu_live as live

        card = dict(uuid="card", free=16000)
        row = dict(uuid="card", baseline=20000)
        with patch.object(live, "driver_handles", return_value=[]):
            self.assertFalse(live.release_verified(None, row, {}, card))
            self.assertTrue(
                live.release_verified(None, row, {}, dict(card, free=20000))
            )
            with patch.object(live, "group_exists", return_value=True):
                self.assertFalse(
                    live.release_verified(None, row, {}, dict(card, free=20000))
                )
        child = dict(pid=33, group=33, start="4", boot="c", state="S")
        with (
            patch.object(live, "driver_handles", return_value=[34]),
            patch.object(live.os, "getpgid", return_value=33),
            patch.object(live, "process", return_value=child),
        ):
            self.assertFalse(live.known_handles([]))
            self.assertTrue(live.known_handles([child]))
            self.assertFalse(live.known_handles([dict(child, start="5")]))
            self.assertFalse(live.known_handles([dict(child, boot="old")]))

    def test_V08_usage(self):
        self.autonomous_fixture()
        for n, (hours, left) in enumerate([(2, 6), (3, 3), (3, 0)]):
            with self.tx(True) as c:
                row = gpu.enqueue(
                    c, self.i, hours * 3600, "training" if n else "inference", stamp=n
                )
                gpu.dispatch(self.h, c.db, 0)
                for at in (1, 1, hours * 3600):
                    gpu.advance(
                        c,
                        row["id"],
                        at,
                        end="failed" if at > 1 else None,
                        released=at > 1,
                    )
                self.assertEqual(meter.account(c, self.i, True)["remaining"], left)
            self.h = Hub(self.s, self.h.resources, True, autonomous=True)
        self.call(
            "probe.extend", dict(idea=self.i, hours=4, simulated=True, reason="测试")
        )
        with self.tx() as c:
            self.assertEqual(meter.account(c, self.i, True)["remaining"], 0)
            self.assertEqual(len(c.items("notice", code="gpu.80")), 1)

    def evidence(self, c, i):
        row = gpu.enqueue(c, i, 28800, "training", protocol="A", stamp=i)
        gpu.dispatch(self.h, c.db, 0)
        gpu.advance(c, row["id"], 28800, released=True, checkpoint="8")
        history = [
            dict(
                train=10 - j,
                val=12 - j,
                score=j,
                split="validation",
                protocol="A",
                checkpoint=str(j),
            )
            for j in range(9)
        ]
        return (
            row["id"],
            history,
            dict(gap="需要一次对照", benefit="判断可行性", stop="一轮即止"),
        )

    def test_V09_evidence(self):
        self.autonomous_fixture()
        with self.tx(True) as c:
            key, history, params = self.evidence(c, self.i)
            for h, answered in (
                ([dict(x, val=x["score"]) for x in history], False),
                ([], False),
                (history, True),
            ):
                gpu.assess(self.h, c, key, h, answered=answered, **params)
                self.assertFalse(c.items("decision"))
            for _ in range(2):
                gpu.assess(self.h, c, key, history, **params)
            self.assertEqual(len(c.items("decision")), 1)
            gpu.enqueue(c, self.j, 60, stamp="available")
            self.assertEqual(gpu.dispatch(self.h, c.db, 28800)[0]["idea"], self.j)

    def test_V10_continuation(self):
        self.autonomous_fixture()
        for i, choice in [(self.i, "reject"), (self.j, "approve")]:
            with self.tx(True) as c:
                key, h, params = self.evidence(c, i)
                d = gpu.assess(self.h, c, key, h, **params)
            self.dec(d, choice)
            with self.tx(True) as c:
                gpu.assess(self.h, c, key, h, **params)
                self.assertEqual(len(c.items("decision", idea=i)), 1)
                jobs = gpu.dispatch(self.h, c.db, 30000)
                if choice == "reject":
                    self.assertFalse(jobs)
                else:
                    self.assertEqual(jobs[0]["checkpoint"], "8")
                    self.assertEqual(
                        gpu.advance(c, jobs[0]["id"], 33600, released=True)["charged"],
                        3600,
                    )
                    self.assertEqual(meter.account(c, i, True)["remaining"], 0)

    def test_V11_long_training(self):
        self.autonomous_fixture()
        v = self.variant(dict(id=self.i, revision=1))
        self.assertEqual(self.propose(v, device="gpu", hours=25)["status"], "handoff")
        self.propose(v)
        self.assertEqual(self.finish()["task"][0]["status"], "succeeded")
        self.assertFalse(self.snap()["decision"])

    def test_V12_report(self):
        self.autonomous_fixture()
        v = self.variant(dict(id=self.i, revision=1))
        self.propose(v)
        t = self.finish()["task"][0]
        self.call(
            "validation.record",
            dict(
                idea=self.i,
                kind="delivery",
                stage="核验",
                text="基线报告",
                limits="仅合成样例",
                conclusion="泛化证据不足",
                reproduce="python3 main.py",
                evidence=[t["id"]],
            ),
        )
        self.assertFalse(self.snap()["decision"])
        self.assertEqual(len(self.snap()["validation"]), 1)
        self.expect(
            "SCOPE_DENIED",
            lambda: self.propose(v, purpose="training", split_role="test"),
        )

    def test_V13_migrate(self):
        i, v, r, d = self.group()
        self.s.autonomous = True
        for _ in range(2):
            autonomy.migrate(self.h)
        self.assertEqual(self.snap()["decision"][0]["status"], "expired")
        self.assertFalse(self.snap()["task"])
        self.call("run.stop", dict(scope="pause_all", revision=1))
        self.propose(v)
        self.h.tick()
        self.assertEqual(self.snap()["task"][0]["status"], "queued")
        self.s.autonomous = False
        self.h.tick()
        self.assertEqual(self.snap()["task"][0]["status"], "queued")

    def test_V14_no_gpu(self):
        self.autonomous_fixture()
        v = self.variant(dict(id=self.i, revision=1))
        self.assertEqual(self.propose(v, device="gpu", hours=1)["status"], "blocked")
        self.assertFalse(self.snap()["task"] or self.snap()["decision"])
        self.assertFalse(self.snap()["validation_policy"]["gpu_live"])

    def test_V15_two_cards(self):
        self.autonomous_fixture()
        with self.tx(True) as c:
            r = gpu.enqueue(c, self.i, 14400, devices=(0, 1), stamp="both")
            gpu.dispatch(self.h, c.db, 0)
            gpu.enqueue(c, self.j, 400, devices=(1,), stamp="next")
            self.assertFalse(gpu.dispatch(self.h, c.db, 600))
            gpu.advance(c, r["id"], 14400, released=True)
            self.assertEqual(meter.account(c, self.i, True)["used"], 8)
            self.assertEqual(gpu.dispatch(self.h, c.db, 14400)[0]["idea"], self.j)
            other = meter.account(c, self.j, True)
            self.assertEqual(other["used"], 0)
            self.assertEqual(other["reserved"], 400 / 3600)
            self.assertEqual(other["remaining"] + other["reserved"], 8)
