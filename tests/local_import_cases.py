"""用临时 Windows 文件和隔离 WSL 数据库验证真实工具调用路径。"""

import base64
import os
import contextlib
from pathlib import Path
import secrets
import subprocess
import tempfile
from unittest.mock import patch

from server import local_imports as local, storage, t3_socket
from server.t3_bridge import T3
from server.t3_review import make_payload


class LocalImportCases:
    def local_setup(self):
        self.project(empty=True)
        self.i_local = self.idea("本地文件接入")
        self.h.t3 = T3("/unused", self.tmp / "local-t3", 1234)
        self.local_key = self.local_bind(self.i_local)
        tmpdir = Path(__file__).resolve().parents[1] / "outputs"
        tmpdir.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(prefix="yanxu-local-", dir=tmpdir)
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "资料 甲"
        self.source.mkdir()
        self.windows = str(self.source) if os.name=="nt" else subprocess.check_output(
            ["wslpath", "-w", str(self.source)], text=True
        ).strip()
        (self.source / "manifest.json").write_bytes("研究资料\n".encode("utf8"))

    def local_bind(self, i):
        key = secrets.token_hex(32)
        with self.tx(True) as c:
            d = self.h.link_request(
                c,
                dict(
                    idea=i["id"] if i else None,
                    role="agent" if i else "manager",
                    thread=storage.uid("thread"),
                    session_key=storage.secure_hash(key),
                ),
            )
        self.dec(d)
        return key

    def local_tool(self, op, key=None, **params):
        return t3_socket.execute(
            self.h, dict(op="local_" + op, key=key or self.local_key, args=params)
        )

    def local_request(self):
        p = self.local_tool("preview", path=self.windows)
        return self.local_tool("import", path=self.windows, signature=p["signature"])

    def test_T69_windows_import_automatic_and_mcp(self):
        self.local_setup()
        (self.source / ".env").write_text("TOKEN=test\n")
        (self.source / "unsafe.txt").write_text("password=example")
        (self.source / "points.ply").write_bytes(b"ply\n\0\xf0")
        scan = self.local_tool("preview", path=self.windows)
        self.assertEqual((scan["included"], scan["excluded"]), (2, 2))
        self.assertEqual(
            self.local_tool("preview", path=str(self.source))["signature"], scan["signature"]
        )
        req = self.local_request()
        self.assertEqual(req, self.local_request())
        key = req["import_id"]
        where = self.s.root / "imports" / key
        self.assertFalse(where.exists())
        self.assertIsNone(req["decision"])
        self.assertEqual(
            self.local_tool("read", import_id=key, path="manifest.json")["status"], "queued"
        )
        with self.tx() as c:
            self.assertFalse(c.items("decision", type="local_import"))
        local.tick(self.h)
        info = self.local_tool("read", import_id=key)
        self.assertEqual(info["status"], "ready", info)
        self.assertEqual(self.local_request()["import_id"], key)
        self.assertFalse((where / ".env").exists() or (where / "unsafe.txt").exists())
        self.assertEqual((where / "manifest.json").read_text(), "研究资料\n")
        self.assertFalse((where / "manifest.json").stat().st_mode & 0o222)
        (self.source / "manifest.json").write_text("已修改")
        self.assertEqual(
            self.local_tool("read", import_id=key, path="manifest.json")["content"], "研究资料\n"
        )
        self.assertEqual(
            self.local_tool("read", import_id=key, path="manifest.json", length=4)["next_offset"], 3
        )
        self.assertEqual(
            self.local_tool("read", import_id=key, path="manifest.json", offset=3)["content"],
            "究资料\n",
        )
        binary = self.local_tool("read", import_id=key, path="points.ply", encoding="base64")
        self.assertEqual(base64.b64decode(binary["content"]), b"ply\n\0\xf0")
        self.expect(
            "UNSAFE_FILE", lambda: self.local_tool("read", import_id=key, path="points.ply")
        )
        self.assertEqual(
            t3_socket.execute(self.h, dict(op="summary", key=self.local_key))["local_imports"][0][
                "import_id"
            ],
            key,
        )
        self.assertFalse(self.snap()["task"])
        self.assertFalse([w for w in self.snap()["wake"] if w["purpose"] != "handoff"])

    def test_T70_local_import_rejects_changed_preview(self):
        self.local_setup()
        file = self.source / "input.txt"
        file.write_text("before")
        scan = self.local_tool("preview", path=str(file))
        file.write_text("change")
        self.expect(
            "STALE_REVISION",
            lambda: self.local_tool("import", path=str(file), signature=scan["signature"]),
        )
        req = self.local_request()
        file.write_text("before")
        local.tick(self.h)
        self.assertEqual(self.local_tool("read", import_id=req["import_id"])["status"], "failed")
        self.assertFalse(list((self.s.root / "imports").iterdir()))

    def test_T71_local_import_access_scope(self):
        self.local_setup()
        req = self.local_request()
        local.tick(self.h)
        key = req["import_id"]
        other = self.local_bind(self.idea("另一个 Idea"))
        manager = self.local_bind(None)
        for peer in (other, manager):
            self.expect("SCOPE_DENIED", lambda: self.local_tool("read", peer, import_id=key))
        self.expect(
            "SCOPE_DENIED", lambda: self.local_tool("preview", path=self.windows, idea="spoof")
        )
        for path in (
            "/mnt/e",
            "/mnt/e/../c/test",
            "/tmp/a",
            "E:\\",
            r"\\host\path",
            r"C:\Users\test\.ssh\config",
        ):
            self.expect("SCOPE_DENIED", lambda: self.local_tool("preview", path=path))
        item = self.s.root / "imports" / key
        (item / "unlisted").write_text("unlisted")
        for path in ("../secret", "/tmp/data", "unlisted", r"a\b"):
            self.expect("SCOPE_DENIED", lambda: self.local_tool("read", import_id=key, path=path))
        file = item / "manifest.json"
        file.chmod(0o600)
        file.write_text("X" * file.stat().st_size)
        self.expect(
            "STALE_REVISION", lambda: self.local_tool("read", import_id=key, path=file.name)
        )
        file.unlink()
        file.symlink_to(self.source / "manifest.json")
        self.expect("SCOPE_DENIED", lambda: self.local_tool("read", import_id=key, path=file.name))
        self.expect("SCOPE_DENIED", lambda: self.call("import.preview", dict(source=key)))

    def test_T72_local_rejection_budget_and_unlink(self):
        self.local_setup()
        with patch.object(self.s, "limit", 1):
            req = self.local_request()
            self.assertEqual(req["status"], "pending")
            self.assertEqual(self.local_request(), req)
            with self.tx() as c:
                d = c.get(req["decision"])
                row = c.items("delivery", decision=d["id"])[0]
                detail = make_payload(c, d, row, self.h)
                self.assertIn("磁盘预算不足", detail["question"])
                self.assertIn("资料 甲", detail["question"])
                self.assertNotIn("研究资料", detail["question"])
        self.dec(self.snap()["decision"][-1], "reject")
        local.tick(self.h)
        self.assertEqual(self.local_tool("read", import_id=req["import_id"])["status"], "rejected")
        with patch.object(local, "MAX_BYTES", 1):
            self.expect(
                "DISK_BUDGET",
                lambda: self.local_tool("preview", path=self.windows, mode="snapshot"),
            )
        req = self.local_request()
        b = self.snap()["binding"][0]
        self.call("session.unlink", dict(id=b["id"], revision=b["revision"]))
        local.tick(self.h)
        self.assertTrue(self.local_tool("read", import_id=req["import_id"])["unbound"])
        self.assertFalse(list((self.s.root / "imports").iterdir()))

    def test_T73_local_import_stdio_gateway(self):
        self.local_setup()
        path = self.s.root / "state/research.sock"
        if os.name=="nt":
            from server.win_ipc import gateway
            path=self.s.root/"state/research.pipe"
        else:
            gateway=t3_socket.gateway
        with gateway(self.h), contextlib.ExitStack() as stack:
            import t3.mcp as mcp

            stack.enter_context(patch.object(mcp, "KEY", self.local_key))

            def call(name, **args):
                result = mcp.answer(
                    "tools/call", dict(name="yanxu_local_" + name, arguments=args), str(path)
                )
                self.assertFalse(result["isError"], result)
                return result["structuredContent"]

            scan = call("preview", path=self.windows)
            req = call("import", path=self.windows, signature=scan["signature"])
            self.assertEqual(req["status"], "queued")
            local.tick(self.h)
            self.assertEqual(
                call("read", import_id=req["import_id"], path="manifest.json")["content"],
                "研究资料\n",
            )

    def ready_ref(self, path, mode):
        preview = self.local_tool("preview", path=str(path), mode=mode)
        req = self.local_tool("import", path=str(path), mode=mode, signature=preview["signature"])
        local.tick(self.h)
        info = self.local_tool("read", import_id=req["import_id"])
        self.assertEqual(info["status"], "ready", info)
        self.assertFalse((self.s.root / "imports" / req["import_id"]).exists())
        return info

    def test_reference_cpu_inputs(self):
        self.local_setup()
        weights = self.source.parent / "test.pth"
        weights.write_bytes(b"model")
        (self.source / "ignored.txt").write_text("password=hidden")
        data = self.ready_ref(self.source, "dataset")
        self.assertEqual(data["included"], 1)
        weight = self.ready_ref(weights, "auto")
        self.assertEqual(weight["mode"], "weights")
        (self.source / "new.txt").write_text("late")
        script = """import json,os
from pathlib import Path
d=Path(os.environ['YANXU_DATASET'])
w=Path(os.environ['YANXU_WEIGHTS'])
assert w.read_bytes()==b'model'
assert (d/'manifest.json').read_text()=='研究资料\\n'
assert not (d/'ignored.txt').exists() and not (d/'new.txt').exists()
for p in (w,d/'manifest.json'):
    try:p.write_bytes(b'forbidden')
    except OSError:pass
    else:raise RuntimeError('write allowed')
(Path(os.environ['YANXU_OUTPUT_DIR'])/'metric.txt').write_text('ok')
print(json.dumps({'metrics':{'read':1}}))
"""
        v = self.save(self.variant(self.i_local), {"main.py": script})
        self.call("control.start")
        r = self.plan(
            v, dataset=data["input"], weights=weight["input"], output_files=["metric.txt"]
        )
        self.enqueue(r, all=True)
        task = self.finish()["task"][-1]
        folder = self.s.root / task["path"]
        self.assertEqual(
            task["status"],
            "succeeded",
            (task["reason"], (folder / "stderr").read_text(), (folder / "result.json").read_text()),
        )
        self.assertEqual((folder / "output/metric.txt").read_text(), "ok")
        self.assertEqual(weights.read_bytes(), b"model")
        weights.write_bytes(b"other")
        self.expect(
            "STALE_REVISION",
            lambda: self.local_tool("read", import_id=weight["import_id"], path=weights.name),
        )
        again = self.plan(
            v, dataset=data["input"], weights=weight["input"], output_files=["metric.txt"]
        )
        self.enqueue(again, all=True)
        failed = self.finish()["task"][-1]
        self.assertEqual(failed["failure"], "input_changed")
        self.assertNotEqual(failed["path"], task["path"])
        self.assertEqual((folder / "output/metric.txt").read_text(), "ok")
        self.expect("SCOPE_DENIED", lambda: self.plan(v, dataset=weight["input"]))
        other = self.save(self.variant(self.idea("other")), {"main.py": script})
        self.expect("SCOPE_DENIED", lambda: self.plan(other, dataset=data["input"]))

    def test_reference_large_read(self):
        self.local_setup()
        path = self.source / "big.ply"
        with path.open("wb") as fp:
            fp.seek((512 << 20) - 2)
            fp.write(b"ABCDEF")
        info = self.ready_ref(path, "auto")
        self.assertEqual(info["mode"], "dataset")
        self.assertNotIn("chunks", info["files"][0])
        result = self.local_tool(
            "read", import_id=info["import_id"], path=path.name, offset=(512 << 20) - 2
        )
        self.assertEqual(result["content"], "ABCDEF")
        self.assertGreater(info["bytes"], self.s.limit)

    def test_import_budget_changes_while_queued(self):
        self.local_setup()
        req = self.local_request()
        with patch.object(self.s, "limit", 1):
            local.tick(self.h)
        self.assertEqual(self.local_tool("read", import_id=req["import_id"])["status"], "pending")
        local.tick(self.h)
        self.assertFalse(list((self.s.root / "imports").iterdir()))
        self.dec(self.snap()["decision"][-1])
        local.tick(self.h)
        self.assertEqual(self.local_tool("read", import_id=req["import_id"])["status"], "ready")

    def test_import_approval_cannot_raise_limit(self):
        self.local_setup()
        with patch.object(self.s, "limit", 1):
            req = self.local_request()
            self.dec(self.snap()["decision"][-1])
            local.tick(self.h)
            self.assertEqual(self.s.limit, 1)
        self.assertEqual(self.local_tool("read", import_id=req["import_id"])["status"], "failed")
        self.assertFalse(list((self.s.root / "imports").iterdir()))
