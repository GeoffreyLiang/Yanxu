"""Android bridge regression. Only fake sessions and synthetic workspaces."""

from unittest.mock import patch

from server import storage
from server.mobile import Desktop, Phone, mobile_id, save
from server.t3_bridge import T3, Bridge


class MobileCases:
    def fixture_phone(self):
        data = dict(
            method="dpop-access-token",
            subject="one-time-token",
            sessionId="paired",
            scopes=["orchestration:operate"],
            connected=True,
            expiresAt="2099-01-01T00:00:00Z",
        )
        path = self.tmp / "mobile.json"
        save(
            path,
            dict(
                enabled=True,
                env="test-site",
                generation=1,
                pin=mobile_id("test-site", data),
                probe="verified",
            ),
        )
        transport = Desktop(path)
        transport.valid = True
        bridge = Phone(self.h, transport)
        bridge.repair()
        return bridge, transport, data

    def test_T39_phone_session_scope(self):
        self.project()
        phone, t, session = self.fixture_phone()
        self.assertTrue(t.verify_browser("paired", [session]).startswith("android_"))
        for key, value in [
            ("sessionId", "unexpected"),
            ("method", "bearer-access-token"),
            ("subject", "mcp-client"),
            ("scopes", ["orchestration:read"]),
            ("expiresAt", "2020-01-01T00:00:00Z"),
        ]:
            altered = dict(session, **{key: value})
            self.expect("SCOPE_DENIED", lambda: t.verify_browser(altered["sessionId"], [altered]))
        phone.manage(dict(action="revoke"))
        self.expect("SCOPE_DENIED", lambda: t.verify_browser("paired", [session]))
        self.assertFalse(phone.enabled)
        with patch.object(
            t, "call", return_value=dict(connect=False, env="test-site", sessions=[session])
        ):
            self.expect(
                "STALE_REVISION", lambda: phone.manage(dict(action="pair", device_hint="other"))
            )
            result = phone.manage(
                dict(action="pair", device_hint=mobile_id("test-site", session)[:8])
            )
            self.assertTrue(result["paired"])

    def test_T40_android_decision_from_native_workflow(self):
        i, v, r, d = self.group()
        web = Bridge(self.h, T3("/unused", self.tmp / "ws", 1111))
        phone, t, session = self.fixture_phone()
        with self.tx(True) as c:
            row = c.items("phone_delivery")[0]
            row = c.update(row, status="sent", run="android_native")
            webrow = c.update(c.items("delivery")[0], status="sent", run="browser_native")
            payload = phone.payload(c, d, row)
            self.assertNotIn("Ctrl+Enter", str(payload))
        answer = dict(
            choice="批准指定编号",
            reason="3，1",
            answeredBySession="paired",
            answeredAt=storage.now(),
        )
        detail = dict(
            run=dict(
                workflow=t.workflow,
                version=1,
                runId=row["run"],
                status="completed",
                result=dict(key=payload["key"], answer=answer),
            ),
            steps=[dict(kind="ask", name="review", status="completed", result=answer)],
        )
        auth, req = t.receive(row, d, payload, detail, [session])
        phone.apply(auth, req)
        phone.apply(auth, req)
        x = self.snap()
        self.assertEqual(x["round"][0]["selected"], [3, 1])
        self.assertEqual(x["decision"][0]["via"], "t3-android")
        self.assertFalse(x["task"])
        self.assertEqual(x["delivery"][0]["status"], "withdraw")
        with patch.object(web.t3, "cli", side_effect=[{"run": {"status": "waiting"}}, "ok"]) as cli:
            web.expire(self.p, webrow["id"])
            self.assertEqual(cli.call_args.args[:3], ("workflow", "cancel", "browser_native"))
        self.assertEqual(self.snap()["delivery"][0]["status"], "closed")
        self.expect(
            "STALE_REVISION",
            lambda: self.call(
                "decision.apply",
                req["args"],
                auth=dict(
                    role="human", actor="web", channel="t3-browser", review_run="browser_native"
                ),
            ),
        )

    def test_T41_phone_refusal_does_not_close_web(self):
        i, v, r, d = self.group()
        phone, t, session = self.fixture_phone()
        from server.rules import Problem

        with self.tx() as c:
            row = c.items("phone_delivery")[0]
        phone.reject(self.p, row["id"], Problem("SCOPE_DENIED", "未核验设备"))
        with self.tx() as c:
            self.assertEqual(len(c.items("phone_delivery", status="queued")), 1)
            self.assertEqual(c.items("delivery")[0]["status"], "queued")
            self.assertEqual(c.get(d["id"])["status"], "pending")
        self.call(
            "decision.apply",
            dict(id=d["id"], revision=d["revision"], signature=d["signature"], decision="reject"),
            auth=dict(role="human", actor="web", channel="t3-browser", review_run="web_native"),
        )
        with self.tx() as c:
            self.assertFalse(c.items("phone_delivery", status="queued"))
            self.assertFalse(c.items("phone_delivery", status="sent"))
        self.assertEqual(self.snap()["decision"][0]["status"], "rejected")

    def test_T42_multi_project_phone_center(self):
        self.group()
        self.project()
        self.idea("用户材料 [外部](https://example.org)")
        phone, t, session = self.fixture_phone()
        with self.tx(True) as c:
            d = c.items("phone_delivery")
            self.assertFalse(d)
        with self.s.tx(True) as db:
            row = db.execute(
                "select project,id from objects where kind='phone_delivery'"
            ).fetchone()
            c = self.h.sysctx(db, row["project"])
            c.update(c.get(row["id"]), run="mobile_run", status="sent")
        doc, count, _ = phone.summary()
        self.assertEqual(doc["progress"].count("个想法"), 2)
        self.assertIn("](/workflows?env=test-site&run=mobile_run)", doc["pending"])
        self.assertNotIn("example.org", doc["progress"])
        self.assertNotIn("127.0.0.1", doc["pending"])
        self.assertEqual(count, 1)
        with patch.object(t, "call", return_value={"delivered": True}) as publish:
            phone.publish()
            phone.publish()
            self.assertEqual(publish.call_count, 1)

    def test_T43_phone_rejects_unknown_or_several_devices(self):
        self.project()
        phone, t, session = self.fixture_phone()
        phone.manage(dict(action="revoke"))
        for candidates in [
            [],
            [session, dict(session, sessionId="mobile2")],
            [dict(session, connected=False)],
        ]:
            with patch.object(
                t, "call", return_value=dict(connect=False, env="test-site", sessions=candidates)
            ):
                self.expect(
                    "STALE_REVISION",
                    lambda: phone.manage(dict(action="pair", device_hint="no-match")),
                )
                self.assertFalse(phone.enabled)

    def test_center_routes_two_projects_and_reports_delivery_failures(self):
        self.project(empty=True)
        phone, t, _ = self.fixture_phone()
        for n in (1, 2):
            if n == 2:
                self.project(empty=True)
            idea = self.idea(f"测试方向{n}")
            self.call("question.ask", dict(idea=idea["id"], title="确认方案", context="测试"))
            with self.tx(True) as c:
                row = c.items("phone_delivery")[0]
                c.update(row, status="sent", run=f"test_run_{n}")
        with patch.object(t, "call", return_value={"delivered": True}) as publish:
            phone.publish()
            phone.publish()
            self.assertEqual(publish.call_count, 1)
            msg = publish.call_args.args[1]["doc"]["pending"]
            for n in (1, 2):
                self.assertIn(f"测试方向{n} · 研究问题", msg)
                self.assertIn(f"/workflows?env=test-site&run=test_run_{n}", msg)
            with self.tx(True) as c:
                c.update(c.items("phone_delivery")[0], status="failed")
            phone.publish()
            msg = publish.call_args.args[1]["doc"]["pending"]
            self.assertIn("手机详情投递失败", msg)
            self.assertIn("run=test_run_1", msg)
            self.assertNotIn("run=test_run_2", msg)
            self.assertEqual(phone.pending_count, 2)

    def test_no_repeat_center_message_when_pending_or_closed(self):
        _, _, _, d = self.group()
        phone, t, _ = self.fixture_phone()
        with self.tx(True) as c:
            c.update(c.items("phone_delivery")[0], status="sent", run="test_run_1")
        with patch.object(t, "call", return_value={"delivered": True}) as post:
            phone.publish()
            self.assertTrue(post.call_args.args[1]["notify"])
            phone.last_write = 0
            phone.publish()
            self.assertFalse(post.call_args.args[1]["notify"])
            with self.tx(True) as c:
                c.update(c.get(d["id"]), status="expired")
            phone.publish()
            self.assertFalse(post.call_args.args[1]["notify"])
            self.assertEqual(phone.pending_count, 0)

    def test_T44_android_cross_channel_race(self):
        i, v, r, d = self.group()
        phone, t, session = self.fixture_phone()
        with self.tx(True) as c:
            x = c.items("phone_delivery")[0]
            c.update(x, status="sent", run="android_native")
            c.update(c.items("delivery")[0], status="sent", run="browser_native")
        from concurrent.futures import ThreadPoolExecutor
        from server.rules import Problem

        def do(channel):
            try:
                run = "android_native" if channel == "t3-android" else "browser_native"
                auth = dict(role="human", actor="test" + run, channel=channel, review_run=run)
                return self.call(
                    "decision.apply",
                    dict(
                        id=d["id"],
                        revision=d["revision"],
                        signature=d["signature"],
                        decision="approve",
                        selected=[1] if channel == "t3-android" else [3],
                    ),
                    auth=auth,
                )["status"]
            except Problem as exc:
                return exc.code

        with ThreadPoolExecutor(2) as threads:
            result = list(threads.map(do, ["t3-browser", "t3-android"]))
        self.assertCountEqual(result, ["approved", "STALE_REVISION"])
        self.assertEqual(
            len([e for e in self.snap()["events"] if e["topic"] == "decision.closed"]), 1
        )
