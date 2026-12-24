"""Windows unified workflow acceptance, using only synthetic answer identities and sample decisions."""

import os
import unittest
from tests.win_live import LAB
from server import storage
from server.win_t3 import NativeT3, NativeBridge
from server.t3_bridge import T3
from server.rules import Problem
from tests.win_regression import WindowsLab
from tests import test_lab


class NativeApproval(WindowsLab):
    def setup_review(self):
        i, v, r, d = self.group()
        t = NativeT3.__new__(NativeT3)
        T3.__init__(t, "offline", self.tmp / "native", 18427)
        t.desktop = object()
        bridge = NativeBridge(self.h, t)
        phone, _, session = self.fixture_phone()
        t.phone = phone
        self.h.require_t3 = True
        with self.tx(True) as c:
            row = c.update(c.items("delivery")[0], status="sent", run="test-windows")
            self.assertFalse(c.items("phone_delivery"))
            payload = bridge.payload(c, d, row)
        return t, bridge, row, d, payload, session

    def check_result(self, mobile):
        t, bridge, row, d, payload, session = self.setup_review()
        if not mobile:
            session.update(
                method="bearer-access-token",
                subject="desktop-bootstrap",
                sessionId="desktop",
            )
        answer = dict(
            choice="批准指定编号",
            reason="2",
            answeredBySession=session["sessionId"],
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
        with self.assertRaises(Problem):
            t.receive(row, d, payload, detail, [dict(session, subject="mcp-client")])
        auth, req = t.receive(row, d, payload, detail, [session])
        self.assertEqual(auth["channel"], "t3-android" if mobile else "t3-desktop")
        bridge.apply(auth, req)
        bridge.apply(auth, req)
        snap = self.snap()
        self.assertEqual(snap["decision"][0]["via"], auth["channel"])
        self.assertEqual(snap["round"][0]["selected"], [2])
        self.assertEqual([x["status"] for x in snap["delivery"]], ["closed"])
        self.assertFalse(snap["task"])

    def test_native_android(self):
        self.check_result(True)

    def test_native_desktop(self):
        self.check_result(False)


if __name__ == "__main__":
    assert os.name == "nt"
    test_lab.TEST_ROOT = LAB
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.TestSuite(
            NativeApproval("test_native_" + k) for k in ("android", "desktop")
        )
    )
    if not result.wasSuccessful():
        raise SystemExit(1)
