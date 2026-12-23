"""桌面会话同步的隔离回归。仅使用 Lab 的数据库和进程内测试替身。"""

import contextlib
import json
import secrets
import uuid
from unittest.mock import patch

from server import storage, t3_socket
from server.desktop_pair import pin_desktop
from server.t3_bridge import T3, Bridge, Offline
from server.t3_desktop import DesktopSync, PIN_FILE, Workbench, desktop_actor


class LocalThreads:
    def __init__(self):
        self.env_id = str(uuid.uuid4())
        self.created = {}
        self.lost = False

    def session(self, *, write=True):
        return contextlib.nullcontext("local")

    def shell(self, token):
        return {
            "threads": list(self.created.values()),
            "archivedThreads": [],
            "projects": [{"id": row["projectId"]} for row in self.created.values()],
        }

    def project(self, token, p, known):
        return p["id"]

    def ensure_idle(self, token, pid, slot, snap):
        key = slot["thread"]
        if key not in self.created:
            self.created[key] = dict(
                id=key, projectId=pid, title=slot["title"], key=secrets.token_hex(32)
            )
        if self.lost:
            raise Offline("合成断线")
        return storage.secure_hash(self.created[key]["key"])


class DesktopCases:
    def test_windows_read_guides_and_summary(self):
        from server.t3_desktop import GUIDE, WINDOWS_READ, install_read_guides

        self.project(empty=True)
        idea = self.idea()
        self.attach_desktop()
        self.sync.sync()
        root = self.t3.home.parent
        custom = root / "workspace/project_custom/AGENTS.md"
        custom.parent.mkdir(parents=True)
        custom.write_text("用户自己的项目指令")
        install_read_guides(self.t3)
        install_read_guides(self.t3)
        self.assertIn(WINDOWS_READ, GUIDE)
        self.assertIn(WINDOWS_READ, (root / ".codex/AGENTS.md").read_text())
        self.assertEqual(custom.read_text(), "用户自己的项目指令")
        self.t3.presets = object()
        with patch("os.path.ismount", side_effect=lambda p: p in ("/mnt/c", "/mnt/e")):
            self.assertEqual(t3_socket.windows_access(self.h)["windows_read"]["drives"], ["C","E"])
        for thread in self.work.created.values():
            summary = t3_socket.execute(self.h, dict(op="summary", key=thread["key"]))
            self.assertIn("windows_read", summary)
            self.assertEqual(summary["local_imports"], [])
        self.assertTrue(idea["id"])
        self.t3.provider = {"echo": True}
        self.assertEqual(t3_socket.windows_access(self.h), {})

    def attach_desktop(self):
        self.work = LocalThreads()
        site = self.tmp / "desktop/.t3"
        (site / "userdata").mkdir(parents=True)
        (site / "userdata/environment-id").write_text(self.work.env_id)
        self.t3 = T3("/unused", site, 18492)
        self.t3.cli = lambda *argv, **kw: []
        self.h.t3 = self.t3
        self.sync = DesktopSync(self.h, self.work)

    def test_T45_desktop_auto_no_model_or_duplicate(self):
        self.project(empty=True)
        one = self.idea("相同标题", draft=True)
        two = self.idea("相同标题")
        self.attach_desktop()
        self.sync.sync()
        x = self.snap()
        self.assertFalse(x["wake"] or x["task"] or x["decision"])
        self.assertEqual(len(self.work.created), 3)
        self.assertEqual(len(x["binding"]), 3)
        self.assertTrue(all("session_key" not in b for b in x["binding"]))
        keyed = {b["idea"]: self.work.created[b["thread"]]["key"] for b in x["binding"]}
        self.assertEqual(set(keyed), {None, one["id"], two["id"]})
        for target, key in keyed.items():
            result = t3_socket.execute(self.h, dict(op="summary", key=key))
            if target:
                self.assertEqual(result["idea"]["id"], target)
            else:
                self.assertTrue(result["manager"])
                self.assertEqual(len(result["project"]["ideas"]), 2)
        self.expect(
            "SCOPE_DENIED",
            lambda: t3_socket.execute(
                self.h,
                dict(
                    op="research",
                    key=keyed[one["id"]],
                    args=dict(action="handoff", params=dict(idea=two["id"])),
                ),
            ),
        )
        self.expect(
            "SCOPE_DENIED",
            lambda: t3_socket.execute(
                self.h,
                dict(op="research", key=keyed[None], args=dict(action="variant.save")),
            ),
        )
        self.sync = DesktopSync(self.h, self.work)
        self.sync.sync()
        self.assertEqual(len(self.work.created), 3)
        self.assertEqual(len(self.snap()["binding"]), 3)
        self.idea("新方向")
        self.sync.sync()
        self.assertEqual(len(self.work.created), 4)
        self.project(empty=True)
        self.sync.sync()
        self.assertEqual(len(self.work.created), 5)
        self.assertEqual([b["role"] for b in self.snap()["binding"]], ["manager"])

    def test_T46_desktop_reconcile_unlink_and_archived_thread(self):
        self.project(empty=True)
        i = self.idea()
        self.attach_desktop()
        self.work.lost = True
        self.sync.sync()
        self.assertTrue(self.sync.status(self.p)["error"])
        self.assertFalse(self.snap()["binding"])
        old = set(self.work.created)
        self.work.lost = False
        self.sync = DesktopSync(self.h, self.work)
        self.sync.sync()
        self.assertEqual(old, set(self.work.created))
        active = {b["idea"]: b for b in self.snap()["binding"]}
        b = active[i["id"]]
        self.call("session.unlink", dict(id=b["id"], revision=b["revision"]))
        self.assertTrue(
            t3_socket.execute(
                self.h, dict(op="summary", key=self.work.created[b["thread"]]["key"])
            )["unbound"]
        )
        self.work.created[active[None]["thread"]]["archivedAt"] = storage.now()
        self.sync = DesktopSync(self.h, self.work)
        self.sync.sync()
        self.assertEqual(self.sync.status(self.p)["missing"], [active[None]["thread"]])
        self.assertEqual(set(self.work.created), old)
        self.assertEqual(sum(b["active"] for b in self.snap()["binding"]), 1)

    def test_T47_desktop_pending_fixture_and_race(self):
        self.project()
        self.idea()
        self.attach_desktop()
        self.sync.sync()
        self.assertFalse(self.work.created)
        self.project(empty=True)
        i = self.idea()
        with self.tx(True) as c:
            c.update(i, status="pending")
        self.sync.sync()
        self.assertEqual(len(self.work.created), 1)
        with self.tx(True) as c:
            c.update(c.get(i["id"]), status="active")
        _, pending, _ = self.sync.plan(self.p)
        with self.tx(True) as c:
            self.h.link_request(c, dict(thread="other_test", idea=i["id"], session_key="test"))
        self.sync.commit(pending[0], self.p, "unused")
        self.assertEqual(len(self.snap()["binding"]), 1)
        self.sync.sync()
        self.assertEqual(len(self.work.created), 1)

    def test_T48_desktop_reject_occupied_target(self):
        self.project(empty=True)
        self.attach_desktop()
        job = self.sync.plan(self.p)[1][0]
        live = dict(
            threadId=job["thread"],
            projectId=self.p,
            title=job["title"],
            runtimeMode="approval-required",
            providerInstanceId="codex",
            status="idle",
            parentThreadId=None,
            archived=False,
            itemCount=0,
        )
        for change in (
            dict(itemCount=1),
            dict(parentThreadId="child"),
            dict(archived=True),
            dict(projectId="foreign"),
            dict(title="other"),
            dict(status="running"),
            dict(runtimeMode="full-access"),
            dict(latestRunId="started"),
        ):
            with patch.object(self.t3, "cli", return_value={"thread": {**live, **change}}):
                self.expect(
                    "CONFLICT",
                    lambda: Workbench(self.t3).ensure_idle(
                        "test",
                        self.p,
                        job,
                        dict(threads=[dict(id=job["thread"])], archivedThreads=[]),
                    ),
                )
        self.assertFalse(self.snap()["binding"])

    def desktop_session(self):
        client = dict(deviceType="desktop", browser="Electron", os="Windows", label="桌面测试")
        record = dict(
            sessionId="desktop-one",
            subject="one-time-token",
            client=client,
            method="dpop-access-token",
            scopes=["orchestration:operate"],
            expiresAt="2099-01-01T00:00:00Z",
        )
        pin = dict(
            version=1,
            env=self.work.env_id,
            sessionHash=storage.secure_hash("desktop-one"),
            labelHash=storage.secure_hash(client["label"]),
        )
        path = self.t3.home.parent / PIN_FILE
        path.write_text(json.dumps(pin))
        path.chmod(0o600)
        return record

    def test_T49_desktop_only_pinned_identity(self):
        self.attach_desktop()
        record = self.desktop_session()
        self.assertTrue(desktop_actor(self.t3, record))
        for change in (
            dict(method="bearer-access-token"),
            dict(subject="mcp-client"),
            dict(scopes=[]),
            dict(expiresAt="2020-01-01T00:00:00Z"),
            dict(sessionId="other"),
            dict(client=dict(record["client"], browser="Chrome")),
            dict(client=dict(record["client"], label="changed")),
            dict(client=dict(record["client"], os="Android")),
        ):
            row = {**record, **change}
            self.expect("SCOPE_DENIED", lambda: self.t3.verify_browser(row["sessionId"], [row]))
        (self.t3.home / "userdata/environment-id").write_text(str(uuid.uuid4()))
        self.assertIsNone(desktop_actor(self.t3, record))

    def test_T50_desktop_response_requires_own_workflow(self):
        _, _, _, d = self.group()
        self.attach_desktop()
        bridge = Bridge(self.h, self.t3)
        session = self.desktop_session()
        bridge.repair()
        with self.tx(True) as c:
            row = c.update(c.items("delivery")[0], status="sent", run="desktop_test")
            payload = bridge.payload(c, d, row)
        answer = dict(
            choice="批准指定编号",
            reason="2",
            answeredBySession=session["sessionId"],
            answeredAt=storage.now(),
        )
        detail = dict(
            run=dict(
                workflow=self.t3.workflow,
                version=1,
                runId=row["run"],
                status="completed",
                result=dict(key=payload["key"], answer=answer),
            ),
            steps=[dict(kind="ask", name="review", status="completed", result=answer)],
        )
        auth, req = self.t3.receive(row, d, payload, detail, [session])
        self.assertEqual(auth["channel"], "t3-desktop")
        bridge.apply(auth, req)
        bridge.apply(auth, req)
        x = self.snap()
        self.assertEqual(x["decision"][0]["via"], "t3-desktop")
        self.assertEqual(x["round"][0]["selected"], [2])
        self.assertFalse(x["task"])
        detail["run"]["runId"] = "unrelated"
        self.expect(
            "STALE_REVISION",
            lambda: self.t3.receive(row, d, payload, detail, [session]),
        )

    def test_T51_desktop_registration_recovery(self):
        import time

        self.attach_desktop()
        record = self.desktop_session()
        record["issuedAt"] = storage.now()
        start = time.time()
        label = "new desktop"
        new = dict(record, sessionId="replacement", client=dict(record["client"], label=label))
        self.assertFalse(pin_desktop(self.t3, label, start, [record]))
        self.expect("INVALID", lambda: pin_desktop(self.t3, label, start, [new, new]))
        self.expect("INVALID", lambda: pin_desktop(self.t3, label, start - 240, [new]))
        self.assertTrue(desktop_actor(self.t3, record))
        self.assertTrue(pin_desktop(self.t3, label, start, [record, new]))
        self.assertTrue(desktop_actor(self.t3, new))
        self.assertIsNone(desktop_actor(self.t3, record))
        self.assertNotIn(new["sessionId"], (self.t3.home.parent / PIN_FILE).read_text())

    def test_T52_idea_agent_requests_draft_activation_only(self):
        self.project(empty=True)
        i = self.idea("可讨论", draft=True)
        other = self.idea("独立草稿", draft=True)
        self.attach_desktop()
        self.sync.sync()
        keys = {b["idea"]: self.work.created[b["thread"]]["key"] for b in self.snap()["binding"]}

        def request(key, **kw):
            return t3_socket.execute(
                self.h,
                dict(
                    op="research",
                    key=key,
                    args=dict(action="idea.request_activation", params=dict(revision=1, **kw)),
                ),
            )["data"]

        self.expect("SCOPE_DENIED", lambda: request(keys[None]))
        self.expect("SCOPE_DENIED", lambda: request(keys[i["id"]], idea=other["id"]))
        self.expect("SCOPE_DENIED", lambda: request(keys[i["id"]], run_selected=True))
        d = request(keys[i["id"]])
        self.assertEqual(d["type"], "activation")
        self.assertEqual(d["id"], request(keys[i["id"]])["id"])
        web = self.call(
            "review.request",
            dict(kind="activation", params=dict(id=i["id"], revision=1)),
        )
        self.assertEqual(d["id"], web["id"])
        self.assertEqual(len(self.snap()["decision"]), 1)
        self.expect("NEEDS_APPROVAL", lambda: self.variant(i))
        self.dec(d)
        s = self.snap()
        self.assertEqual([x["status"] for x in s["idea"]], ["active", "draft"])
        self.assertFalse(s["task"] or s["round"] or s["variant"])
        self.assertEqual(len(s["binding"]), 3)
