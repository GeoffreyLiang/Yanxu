"""仅使用 Lab 的隔离数据库。所有 GPU 读数均为测试输入。"""

import contextlib
import secrets
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from server import demo, meter, storage, t3_socket
from server.rules import Problem
from server.t3_bridge import Bridge, T3
from server.t3_review import make_payload
from server.t3_wake import ready, service_events


class V02:
    def test_only_new_pending_reviews_issue_one_card(self):
        from t3 import mcp

        self.local_setup()
        manager = self.local_bind(None)
        self.assertEqual(
            [t["name"] for t in mcp.TOOLS if "_meta" in t], ["yanxu_review_card"]
        )

        def call(op, key=None):
            return t3_socket.execute(self.h, dict(key=key or self.local_key, op=op))

        self.assertNotIn("show_review_card", call("summary"))
        self.assertEqual(call("review_card"), {"silent": True})
        for _ in range(2):
            result = t3_socket.execute(self.h, dict(
                op="research", key=self.local_key,
                args=dict(action="question.ask", params=dict(title="相同标题", context="合成测试")),
            ))
            self.assertTrue(result["show_review_card"])
        for _ in range(3):
            self.assertTrue(call("summary")["show_review_card"])
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda key: call("review_card", key), [self.local_key, manager]))
        self.assertEqual(sorted(len(r.get("reviews", [])) for r in results), [0, 2])
        self.assertEqual(len([d for d in self.snap()["decision"] if d["status"] == "pending"]), 2)
        for key in (self.local_key, manager):
            self.assertNotIn("show_review_card", call("summary", key))
            self.assertEqual(call("review_card", key), {"silent": True})
        self.call("question.ask", dict(title="项目问题", context="合成测试"))
        self.assertNotIn("show_review_card", call("summary"))
        self.assertEqual(len(call("review_card", manager)["reviews"]), 1)
        d = self.call("question.ask", dict(idea=self.i_local["id"], title="过期", context="测试"))
        with self.tx(True) as c:
            c.update(c.get(d["id"]), expires=time.time() - 1)
        self.assertEqual(call("review_card"), {"silent": True})

    def group(self):
        self.project()
        i = self.idea()
        v = self.variant(i)
        r = self.call("round.propose", demo.fixture_round(v, strengths=[1.0, 0.6, 0.2]))
        d = self.snap()["decision"][-1]
        return i, v, r, d

    def test_T23_measure_concurrent_ideas(self):
        self.project()
        i = self.idea()
        vs = [self.variant(i), self.variant(i)]

        def reserve(index):
            try:
                with self.tx(True) as c:
                    return meter.reserve(c, vs[index]["id"], 2, 1000, True)
            except Problem as exc:
                return exc.code

        with ThreadPoolExecutor(2) as executor:
            rows = list(executor.map(reserve, [0, 1]))
        self.assertEqual(rows.count("NEEDS_APPROVAL"), 1)
        x = next(v for v in rows if isinstance(v, dict))
        other = self.idea("独立方向")
        with self.tx(True) as c:
            meter.settle(c, x["id"], 0, "unknown")
            self.assertEqual(meter.account(c, i["id"], True)["reserved"], 2000 / 3600)
            self.assertEqual(meter.account(c, i["id"])["remaining"], 1)
            self.assertEqual(meter.account(c, other["id"], True)["remaining"], 1)
            meter.settle(c, x["id"], 130.1, "failed")
            self.assertEqual(meter.account(c, i["id"], True)["remaining"], 3339 / 3600)
            self.expect("CONFLICT", lambda: meter.settle(c, x["id"], 1, "completed"))
            z = meter.reserve(c, vs[0]["id"], 1, 3339, True)
            meter.settle(c, z["id"], 3339, "timeout")
            self.assertEqual(meter.account(c, i["id"], True)["remaining"], 0)
            self.expect("NEEDS_APPROVAL", lambda: meter.reserve(c, vs[1]["id"], 1, 1, True))
        d = self.call(
            "probe.extend", dict(idea=i["id"], hours=0.25, simulated=True, reason="补足测算")
        )
        self.assertEqual(
            self.call("probe.status", dict(idea=i["id"], simulated=True))["remaining"], 0
        )
        self.dec(d)
        self.assertEqual(
            self.call("probe.status", dict(idea=i["id"], simulated=True))["remaining"], 0.25
        )

    def test_T74_hour_limit_review_and_accounts(self):
        self.project()
        i = self.idea()
        other = self.idea("另一方向")
        v = self.variant(i)

        def status():
            return self.call("probe.status", dict(idea=i["id"], simulated=True))

        def change(hours):
            return self.call(
                "review.request",
                dict(
                    kind="probe_limit",
                    params=dict(idea=i["id"], hours=hours, simulated=True, before=status()),
                ),
            )

        self.assertEqual(status()["unit"], "GPU 小时")
        self.assertEqual(status()["total"], 1)
        d = change(1.5)
        self.assertEqual(change(1.5)["id"], d["id"])
        self.assertEqual(status()["total"], 1)
        with self.tx() as c:
            payload = make_payload(c, d, c.items("delivery", decision=d["id"])[0], self.h)
            self.assertIn("1.5 GPU 小时", payload["question"])
        self.dec(d)
        self.assertEqual(status()["total"], 1.5)
        with self.tx(True) as c:
            self.assertEqual(meter.account(c, i["id"])["total"], 1)
            self.assertEqual(meter.account(c, other["id"], True)["total"], 1)
            t = meter.reserve(c, v["id"], 2, 2700, True)
        self.assertEqual(status()["remaining"], 0)
        self.expect("INVALID", lambda: change(1))
        with self.tx(True) as c:
            meter.settle(c, t["id"], 900, "completed")
        self.assertEqual(status()["used"], 0.5)
        self.expect("INVALID", lambda: change(0.25))
        self.dec(change(0.75))
        self.assertEqual(status()["remaining"], 0.25)
        self.assertFalse(self.snap()["task"] or self.snap()["wake"])
        self.assertEqual(self.snap()["idea"][0]["sim_meter"], status())

    def test_T75_hour_limit_stale_and_legacy_credits(self):
        self.project()
        i = self.idea()
        args = dict(idea=i["id"])

        def status():
            return self.call("probe.status", args)

        def change(hours):
            return self.call(
                "review.request",
                dict(kind="probe_limit", params=dict(**args, hours=hours, before=status())),
            )

        for invalid in (-1, True, None, "1", 0.000001):
            self.expect("INVALID", lambda: change(invalid))
        self.dec(change(0), "reject")
        self.assertEqual(status()["total"], 1)
        with self.tx(True) as c:
            c.create("credit", dict(**args, seconds=1800, simulated=False))
        self.assertEqual(status()["total"], 1.5)
        stale = change(2)
        self.dec(change(0))
        self.assertEqual(status()["remaining"], 0)
        self.expect("STALE_REVISION", lambda: self.dec(stale))
        extra = self.call("probe.extend", dict(**args, hours=0.1, reason="增加测量样本"))
        self.dec(extra)
        self.assertEqual(status()["remaining"], 0.1)
        self.dec(change(1))
        self.assertEqual(status()["total"], 1)
        self.dec(self.call("probe.extend", dict(**args, seconds=900, reason="兼容旧客户端")))
        self.assertEqual(status()["remaining"], 1.25)
        self.expect(
            "INVALID",
            lambda: self.call("probe.extend", dict(**args, seconds=1, hours=1, reason="重复单位")),
        )

    def test_T24_measurement_and_no_real_device(self):
        i, v, _, _ = self.group()
        a = dict(
            cards=2,
            peak_mib=256,
            steps=40,
            steps_per_epoch=200,
            train_seconds=20,
            epochs=10,
            init_seconds=8,
            eval_seconds=3,
            save_seconds=1,
            saves=4,
        )
        cost = self.call("probe.estimate", a)
        self.assertEqual(cost["wall_seconds"], 1042)
        self.assertEqual(cost["gpu_seconds"], 2084)
        self.assertTrue(cost["partial"])
        self.assertFalse(cost["can_authorize"])
        self.assertFalse(meter.estimate(dict(a, steps=2))["reliable"])
        self.expect("INVALID", lambda: meter.estimate(dict(a, cards=True)))
        self.expect("INVALID", lambda: meter.estimate(dict(a, steps=201)))
        self.expect(
            "CAPABILITY_MISSING",
            lambda: self.call(
                "probe.request", dict(variant=v["id"], revision=v["revision"], cards=1, seconds=30)
            ),
        )
        item = self.call("probe.demo", dict(variant=v["id"], revision=v["revision"], sample=a))
        with self.tx() as c:
            self.expect("NEEDS_APPROVAL", lambda: meter.require_measurement(c, item["id"], v))
        self.assertEqual(self.snap()["idea"][0]["sim_meter"]["used"], 56 / 3600)

    def test_T25_partial_approval_and_typed_config(self):
        _, _, r, d = self.group()
        self.expect("INVALID", lambda: self.dec(d, selected=[1, 1]))
        self.expect("INVALID", lambda: self.dec(d, selected=[True]))
        self.expect("INVALID", lambda: self.dec(d, selected=[]))
        self.dec(d, selected=[3, 1])
        r = self.snap()["round"][-1]
        self.expect("NEEDS_APPROVAL", lambda: self.enqueue(r, config={"strength": 0.6}))
        self.expect("NEEDS_APPROVAL", lambda: self.enqueue(r, config={"strength": 1}))
        tasks = self.enqueue(r, all=True)["tasks"]
        self.assertEqual([t["config"]["strength"] for t in tasks], [0.2, 1.0])
        self.assertTrue(all(t["status"] == "queued" for t in tasks))
        with self.tx(True) as c:
            c.update(c.get(r["id"]), selected=[1, 2, 3])
        self.call("control.start")
        self.h.tick()
        self.assertFalse(self.h.processes)
        self.assertTrue(all("未获批准" in t["reason"] for t in self.snap()["task"]))

    def test_T26_sparse_and_changed_commit(self):
        _, v, _, d = self.group()
        v = self.save(v, {"helper_aux.py": "pass\n"})
        self.expect("STALE_REVISION", lambda: self.dec(d))
        a = demo.fixture_round(v)
        a.update(
            space={"strength": [1, 2], "depth": [3, 4]},
            candidates=[{"strength": 1, "depth": 3}, {"strength": 2, "depth": 4}],
        )
        self.call("round.propose", a)
        decision = self.snap()["decision"][-1]
        self.dec(decision)
        r = self.snap()["round"][-1]
        self.expect("NEEDS_APPROVAL", lambda: self.enqueue(r, config={"strength": 1, "depth": 4}))
        self.assertEqual(len(self.enqueue(r, all=True)["tasks"]), 2)

    def test_T27_browser_only_and_cli_denied(self):
        _, _, _, d = self.group()
        t = T3("/unused", self.tmp / "mock", 1111)
        Bridge(self.h, t)
        self.expect("NEEDS_APPROVAL", lambda: self.dec(d))
        self.expect("NEEDS_APPROVAL", lambda: self.call("control.start"))
        row = self.snap()["delivery"][-1]
        with self.tx() as c:
            payload = make_payload(c, d, row, self.h)
        cli = {
            "choice": "批准全部",
            "answeredBy": "t3 workflow signal",
            "answeredAt": storage.now(),
        }

        def done(a):
            return dict(
                run=dict(
                    workflow="yanxu-review",
                    runId="test",
                    version=1,
                    status="completed",
                    result=dict(key=payload["key"], answer=a),
                ),
                steps=[dict(kind="ask", name="review", status="completed", result=a)],
            )

        row["run"] = "test"
        self.expect("SCOPE_DENIED", lambda: t.receive(row, d, payload, done(cli), []))
        browser = dict(cli, answeredBySession="s", choice="批准指定编号", reason="1，3")
        sess = dict(
            sessionId="s",
            method="browser-session-cookie",
            issuedAt=storage.now(),
            client={"label": "test"},
            scopes=["orchestration:operate"],
            expiresAt="2099-01-01T00:00:00Z",
        )
        self.expect("SCOPE_DENIED", lambda: t.receive(row, d, payload, done(browser), [sess]))
        t.trusted[storage.secure_hash("test")] = {"until": time.time() + 189, "session": None}
        auth, req = t.receive(row, d, payload, done(browser), [sess])
        r = self.h.command(auth, req)
        self.assertEqual(r, self.h.command(auth, req))
        self.assertEqual(r["selected"], [1, 3])
        self.assertEqual(
            len([e for e in self.snap()["events"] if e["topic"] == "decision.closed"]), 1
        )
        self.assertFalse(self.snap()["task"])

    def test_T28_manager_approval_is_specific(self):
        i, v, _, _ = self.group()
        manager = self.grant(i["id"], ["manager.propose", "project.digest"], role="manager")
        self.expect(
            "SCOPE_DENIED",
            lambda: self.call(
                "idea.extend", dict(id=i["id"], revision=1, guidance="侵入"), auth=manager
            ),
        )
        self.expect(
            "SCOPE_DENIED",
            lambda: self.call("variant.save", dict(id=v["id"], revision=1), auth=manager),
        )
        req = dict(
            idea=i["id"], revision=i["revision"], changes={"guidance": "核对对照组"}, why="清除混淆"
        )
        d = self.call("manager.propose", req, auth=manager)
        self.assertEqual(self.snap()["idea"][0]["guidance"], i["guidance"])
        self.dec(d)
        self.assertEqual(self.snap()["idea"][0]["guidance"], "核对对照组")
        self.assertTrue(self.call("project.digest", auth=manager)["history"])
        self.expect(
            "SCOPE_DENIED",
            lambda: self.call(
                "manager.propose",
                dict(req, revision=2, changes={"status": "archived"}),
                auth=manager,
            ),
        )

    def test_T29_t3_account_transfer(self):
        i, v, _, _ = self.group()
        mock = T3("/unused", self.tmp / "workspace", 1111)
        self.h.t3 = mock

        def bind(thread, key):
            with self.tx(True) as c:
                return self.h.link_request(
                    c, dict(thread=thread, idea=i["id"], session_key=storage.secure_hash(key))
                )

        first = secrets.token_hex(32)
        self.dec(bind("thread_one", first))
        req = dict(key=first, op="summary")
        self.assertEqual(t3_socket.execute(self.h, req)["idea"]["id"], i["id"])
        other = secrets.token_hex(32)
        d = bind("thread_two", other)
        self.assertTrue(t3_socket.execute(self.h, dict(key=other, op="summary"))["unbound"])
        self.assertEqual(self.snap()["binding"][0]["active"], True)
        self.dec(d)
        self.assertTrue(t3_socket.execute(self.h, req)["unbound"])
        packet = t3_socket.execute(
            self.h, dict(key=other, op="research", args={"action": "handoff"})
        )["data"]
        self.assertEqual(packet["workspace"][0]["commit"], v["commit"])
        self.assertFalse(packet["running"])
        self.assertEqual(len([b for b in self.snap()["binding"] if b["active"]]), 1)
        self.expect(
            "SCOPE_DENIED",
            lambda: t3_socket.execute(
                self.h, dict(key=other, op="research", args=dict(action="decision.apply"))
            ),
        )
        service_events(self.h, mock)
        self.assertEqual(self.snap()["wake"][-1]["status"], "blocked")

    def test_T30_recover_outbox_and_no_human_impersonation(self):
        _, _, r, d = self.group()
        b = Bridge(self.h, T3("/unused", self.tmp / "workspace", 1111))
        with patch.object(b.t3, "start", return_value="run_demo") as start:
            b.poll()
            with patch.object(
                b.t3, "cli", return_value=[{"runId": "run_demo", "status": "waiting"}]
            ):
                Bridge(self.h, b.t3).poll()
            self.assertEqual(start.call_count, 1)
        with self.tx(True) as c:
            c.update(c.get(d["id"]), expires=time.time() - 10)
        with patch.object(b.t3, "cli", return_value={"run": {"status": "cancelled"}}):
            b.poll()
        self.assertEqual(self.snap()["decision"][-1]["status"], "expired")
        self.assertFalse(self.snap()["task"])
        self.assertEqual(self.snap()["delivery"][-1]["status"], "expired")
        self.assertEqual(self.snap()["round"][-1]["status"], "expired")

    def test_T31_no_prompt_as_reply(self):
        info = dict(
            threadId="t3-main",
            status="completed",
            pendingRequestCount=1,
            activeRunId=None,
            archived=False,
            providerInstanceId="offline",
            model="echo",
        )
        auth = {"thread": "t3-main"}
        provider = dict(instance="offline", model="echo")
        self.assertFalse(ready(info, auth, provider))
        self.assertFalse(ready(dict(info, activeRunId="r", pendingRequestCount=0), auth, provider))
        self.assertTrue(ready(dict(info, pendingRequestCount=0), auth, provider))
        self.expect("CONFLICT", lambda: ready(dict(info, archived=True), auth, provider))

    def test_T32_migration_and_restore(self):
        _, _, _, _ = self.group()
        self.s.upgrade_web()
        self.s.upgrade_web()
        archives = list((self.s.root / "backups").glob("before_v02*.zip"))
        self.assertEqual(len(archives), 1)
        with self.s.tx() as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
        from server import backup

        digest = archives[0].with_suffix(".sha256").read_text().split()[0]
        result = backup.restore(archives[0], self.tmp / "rolled-back", digest, 80 << 20)
        self.assertTrue(result["paused"])
        with contextlib.closing(sqlite3.connect(self.tmp / "rolled-back/state/hub.db")) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)

    def test_T33_fail_notify_interactive_budget(self):
        self.project()
        i = self.idea()
        v = self.save(self.variant(i), {"main.py": "raise RuntimeError('synthetic error')\n"})
        t = T3("/unused", self.tmp / "mock", 1111)
        self.h.t3 = t
        with self.tx(True) as c:
            link = self.h.link_request(c, dict(thread="test_main", idea=i["id"], session_key="abc"))
        self.dec(link)
        service_events(self.h, t)
        self.assertEqual(self.snap()["wake"][-1]["status"], "blocked")
        self.call("control.start")
        r = self.plan(v)
        service_events(self.h, t)
        thread = dict(
            threadId="test_main",
            providerInstanceId="provider",
            model="local",
            archived=False,
            pendingRequestCount=0,
            activeRunId=None,
            status="completed",
            runtimeMode="approval-required",
        )
        with patch.object(t, "cli", return_value={"thread": thread}):
            d = self.call(
                "review.request",
                dict(
                    kind="notify",
                    params=dict(id=self.snap()["binding"][0]["id"], revision=1, minutes=1, turns=1),
                ),
            )
        self.dec(d)
        self.enqueue(r, all=True)
        self.assertEqual(self.finish()["task"][0]["status"], "failed")
        with patch.object(
            t,
            "cli",
            side_effect=[{"thread": thread}, {"threadId": "test_main", "status": "completed"}],
        ) as cli:
            service_events(self.h, t)
            self.assertEqual(cli.call_count, 2)
            self.assertIn("重新估算", cli.call_args.kwargs["data"])
        x = self.snap()
        self.assertEqual(x["wake"][-1]["purpose"], "diagnose")
        self.assertEqual(x["wake"][-1]["status"], "delivered")
        self.assertEqual(x["binding"][0]["interactive_wake"]["turns"], 0)
        self.assertEqual(len(x["task"]), 1)
        self.call("control.end")
        self.assertFalse(self.snap()["binding"][0].get("interactive_wake"))

    def test_T34_mcp_project_manager_is_read_only(self):
        i, v, r, d = self.group()
        self.h.t3 = T3("/unused", self.tmp / "mock", 1111)
        token = secrets.token_hex(32)
        with self.tx(True) as c:
            link = self.h.link_request(
                c,
                dict(thread="test_manager", role="manager", session_key=storage.secure_hash(token)),
            )
        self.dec(link)

        def request(action, **kwargs):
            return t3_socket.execute(
                self.h, dict(op="research", key=token, args=dict(action=action, params=kwargs))
            )

        self.assertTrue(t3_socket.execute(self.h, dict(op="summary", key=token))["manager"])
        for op in (
            "idea.extend",
            "variant.save",
            "round.propose",
            "experiment.enqueue",
            "decision.apply",
            "session.bind",
        ):
            self.expect("SCOPE_DENIED", lambda: request(op, idea=i["id"]))
        self.expect("SCOPE_DENIED", lambda: request("question.ask", idea=i["id"]))
        decision = request(
            "manager.propose",
            idea=i["id"],
            revision=i["revision"],
            changes={"guidance": "建议A"},
            why="待审",
        )["data"]
        self.dec(decision, "reject")
        self.assertEqual(self.snap()["idea"][0]["revision"], 1)
        self.assertFalse(self.snap()["task"])

    def test_T35_review_failure_no_dispatch(self):
        i, v, r, d = self.group()
        self.call("control.start")
        self.call("run.stop", dict(scope="pause", revision=self.snap()["project"]["revision"]))
        self.expect("NEEDS_APPROVAL", lambda: self.dec(d, run_selected=True))
        self.assertEqual(self.snap()["decision"][-1]["status"], "pending")
        self.assertFalse(self.snap()["task"])
        self.dec(d, "reject")
        self.assertEqual(self.snap()["round"][-1]["status"], "rejected")

    def test_T36_account_outcome_unknown(self):
        self.project()
        i = self.idea()
        v = self.variant(i)
        with self.tx(True) as c:
            t = meter.reserve(c, v["id"], 2, 1800, True)
            meter.settle(c, t["id"], 0, "unknown")
            self.expect("NEEDS_APPROVAL", lambda: meter.reserve(c, v["id"], 1, 1, True))
        self.assertEqual(self.snap()["idea"][0]["sim_meter"]["reserved"], 1)
        with self.tx(True) as c:
            meter.settle(c, t["id"], 1802, "timeout")
            self.assertEqual(meter.account(c, i["id"], True)["remaining"], 0)
            self.assertEqual(c.get(t["id"])["overrun"], 4)

    def test_T37_change_after_decision(self):
        i, v, r, d = self.group()
        self.dec(d, selected=[1])
        chosen = self.snap()["round"][0]
        self.call("idea.extend", dict(id=i["id"], revision=i["revision"], constraints="只许新协议"))
        self.expect("NEEDS_APPROVAL", lambda: self.enqueue(chosen, all=True))
        self.assertFalse(self.snap()["task"])

    def test_T38_recover_lost_ack(self):
        i, v, r, d = self.group()
        t = T3("/unused", self.tmp / "mock", 1111)
        bridge = Bridge(self.h, t)
        from server.t3_bridge import Offline

        keys = []

        def send(payload):
            keys.append(payload["key"])
            if len(keys) == 1:
                raise Offline("模拟丢失启动确认")
            return "same"

        with patch.object(t, "start", side_effect=send):
            with self.assertRaises(Offline):
                bridge.poll()
            Bridge(self.h, t).poll()
        self.assertEqual(keys[0], keys[1])
        self.assertEqual(len(self.snap()["delivery"]), 1)
        self.assertFalse(self.snap()["task"])
