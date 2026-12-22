"""独立合成重建。只涉及 Lab 分配的临时根和未联网的小文件。"""

import json
import os
import subprocess
import sys
from unittest.mock import patch

from reconstruct import reconstruction_output
from server import backup, demo, engine, reconstruction_files, storage, t3_socket
from server.t3_bridge import Bridge
from server.t3_review import ACCEPT_OUTPUT, KEEP_OUTPUTS, REPLACE_OUTPUT, make_payload, parse_answer

CLOUD = b"ply\nformat ascii 1.0\nelement vertex 1\nproperty float x\nproperty float y\nproperty float z\nend_header\n1 2 3\n"


class ReconstructionCases:
    def _version(self, first=None, idea=None, **more):
        if first:
            args = dict(idea=first["idea"], series=first["series"])
        else:
            if not self.p:
                self.project(empty=True)
            args = dict(
                idea=idea or self.idea()["id"], model="深度补全", dataset="样本", split="留出视角"
            )
        return self.call("reconstruction.prepare", {**args, **more})

    def _output(self, v):
        return self.s.root / v["path"]

    def _result(self, v):
        return next(x for x in self.snap()["reconstruction"] if x["id"] == v["id"])

    def _submit_cloud(self, v, with_protected=False, extra=None):
        with reconstruction_output(self._output(v)) as folder:
            (folder / "pred").mkdir()
            (folder / "pred/场景 A.ply").write_bytes(CLOUD)
            (folder / "depth.pgm").write_bytes(b"P5\n1 1\n255\n\x80")
            if with_protected:
                for name in (
                    "model.pth",
                    "model.pt",
                    "a.ckpt",
                    "weights.safetensors",
                    "inputs.ply",
                    "config.yaml",
                    "train.log",
                    "metrics.csv",
                    "log.json",
                    "checkpoint.png",
                    "unknown.npy",
                    "data.npz",
                    "main.py",
                ):
                    (folder / name).write_bytes(b"keep")
            if extra:
                extra(folder)
        self.h.reconstruction_tick()
        self.assertEqual(self._result(v)["status"], "ready")
        return next(d for d in self.snap()["decision"] if d["subject"] == v["id"])

    def _decision_args(self, d, choice):
        with self.tx() as c:
            job = c.items("delivery", decision=d["id"])[-1]
            payload = make_payload(c, d, job, self.h)
        self.assertEqual(payload["choices"][0]["value"], KEEP_OUTPUTS)
        self.assertIn(d["details"]["keep"]["version"], payload["question"])
        for item in d["details"]["older"]:
            self.assertIn(item["id"], payload["question"])
        return parse_answer(d, payload, {"choice": choice})

    def _accept_output(self, d):
        choice = REPLACE_OUTPUT if d["details"]["older"] else ACCEPT_OUTPUT
        return self.call("decision.apply", self._decision_args(d, choice))

    def test_T53_output_retention_user_confirmation_and_restart(self):
        v1 = self._version()
        d1 = self._submit_cloud(v1, True)
        self._accept_output(d1)
        self.h.reconstruction_tick()
        self.assertEqual(self._result(v1)["status"], "current")
        self.assertEqual(self._result(v1)["count"], 2)
        protected = self._output(v1) / "late.ply"
        protected.write_bytes(CLOUD)
        v2 = self._version(v1)
        d2 = self._submit_cloud(v2)
        self.assertEqual(d2["details"]["count"], 2)
        self.assertEqual([x["id"] for x in d2["details"]["older"]], [v1["id"]])
        old = self._output(v1) / "pred/场景 A.ply"
        self.h.reconstruction_tick()
        self.assertTrue(old.exists())
        self.expect("SCOPE_DENIED", lambda: self.dec(d2))
        self.h.require_t3 = True
        args = self._decision_args(d2, REPLACE_OUTPUT)
        self.expect("NEEDS_APPROVAL", lambda: self.call("decision.apply", args))
        self.expect(
            "NEEDS_APPROVAL", lambda: self.call("decision.apply", args, auth=dict(role="agent"))
        )
        auth = dict(role="human", actor="t3web_scenario", channel="t3-browser", review_run="case2")
        result = self.call("decision.apply", args, "accept_test_v02", auth)
        self.assertEqual(result, self.call("decision.apply", args, "accept_test_v02", auth))
        self.assertTrue(old.exists(), "确认事务不能直接触碰文件")
        self.h = engine.Hub(self.s, self.h.resources, True)
        self.h.reconstruction_tick()
        self.assertEqual(self._result(v1)["status"], "cleaned")
        self.assertEqual(self._result(v2)["removed"], d2["details"]["bytes"])
        self.assertFalse(old.exists())
        self.assertFalse((self._output(v1) / "depth.pgm").exists())
        self.assertEqual(protected.read_bytes(), CLOUD)
        kept = [p for p in self._output(v1).iterdir() if p.is_file() and p != protected]
        self.assertEqual(len(kept), 13)
        self.assertTrue(all(p.read_bytes() == b"keep" for p in kept))
        self.assertEqual((self._output(v2) / "pred/场景 A.ply").read_bytes(), CLOUD)
        self.assertEqual(self.call("reconstruction.files", {"id": v1["id"]})["total"], 2)
        old.write_bytes(b"new unregistered file")
        self.h.reconstruction_tick()
        self.assertTrue(old.exists())

    def test_T54_rejected_expired_and_failed_results_stay(self):
        v1 = self._version()
        self._submit_cloud(v1)
        old = self._output(v1) / "depth.pgm"
        v2 = self._version(v1)
        d = self._submit_cloud(v2)
        self.call("decision.apply", self._decision_args(d, KEEP_OUTPUTS))
        self.h.reconstruction_tick()
        self.assertTrue(old.exists())
        again = self.call(
            "reconstruction.review", dict(id=v2["id"], revision=self._result(v2)["revision"])
        )
        with self.tx(True) as c:
            expired = c.update(c.get(again["id"]), expires=0)
        self.expect("STALE_REVISION", lambda: self._accept_output(expired))
        for bad in ("crash", "empty", "unknown"):
            v = self._version(v1)
            with self.assertRaises((RuntimeError, ValueError)):
                with reconstruction_output(self._output(v)) as folder:
                    if bad == "crash":
                        (folder / "partial.ply").write_bytes(CLOUD)
                        raise RuntimeError(bad)
                    if bad == "unknown":
                        (folder / "data.pt").write_bytes(b"keep")
            self.h.reconstruction_tick()
            self.assertEqual(self._result(v)["status"], "failed")
            self.assertFalse(any(d["subject"] == v["id"] for d in self.snap()["decision"]))
            self.assertTrue(old.exists())
        with self.assertRaises(ValueError):
            with reconstruction_output(self._output(v1)):
                self.fail("不能重复使用版本目录")

    def test_T55_recheck_every_manifest_before_first_delete(self):
        for change in ("new", "old", "symlink", "hardlink", "dir"):
            first = self._version()
            self._submit_cloud(first)
            new = self._version(first)
            d = self._submit_cloud(new)
            self._accept_output(d)
            subject = self._output(new if change == "new" else first)
            sample = subject / "pred/场景 A.ply"
            outside = self.tmp / ("outside" + change)
            outside.write_bytes(CLOUD)
            if change == "symlink":
                sample.unlink()
                sample.symlink_to(outside)
            elif change == "hardlink":
                sample.unlink()
                os.link(outside, sample)
            elif change == "dir":
                sample.parent.rename(subject / "moved")
                sample.parent.symlink_to(subject / "moved", target_is_directory=True)
            else:
                sample.write_bytes(CLOUD.replace(b"1 2 3", b"3 2 1"))
            self.h.reconstruction_tick()
            self.assertEqual(self._result(new)["status"], "blocked")
            self.assertTrue((self._output(first) / "depth.pgm").is_file())
            self.assertEqual(outside.read_bytes(), CLOUD)

    def test_T56_no_scope_widening_and_no_cross_idea(self):
        first = self._version()
        d1 = self._submit_cloud(first)
        other = self._version(idea=first["idea"])
        self._submit_cloud(other)
        second_idea = self.idea("另一个 Idea")
        self.expect(
            "SCOPE_DENIED",
            lambda: self.call(
                "reconstruction.prepare", dict(idea=second_idea["id"], series=first["series"])
            ),
        )
        self.expect("INVALID", lambda: self._version(first, split="其他"))
        self.expect("INVALID", lambda: self._version(first, path="/tmp"))
        v2 = self._version(first)
        v3 = self._version(first)
        third = self._submit_cloud(v3)
        second = self._submit_cloud(v2)
        self.expect("STALE_REVISION", lambda: self._accept_output(third))
        fixed = self.call(
            "reconstruction.review", dict(id=v3["id"], revision=self._result(v3)["revision"])
        )
        self.assertEqual([r["id"] for r in fixed["details"]["older"]], [first["id"], v2["id"]])
        self._accept_output(fixed)
        self.expect("STALE_REVISION", lambda: self._accept_output(second))
        self.h.reconstruction_tick()
        self.expect("STALE_REVISION", lambda: self._accept_output(d1))
        self.assertTrue((self._output(other) / "depth.pgm").exists())
        self.assertTrue((self._output(v3) / "depth.pgm").exists())
        self.assertEqual(self._result(v2)["status"], "cleaned")
        self.project(empty=True)
        self.expect("SCOPE_DENIED", lambda: self.call("reconstruction.files", {"id": first["id"]}))

    def test_T57_forged_receipt_never_registers_paths(self):
        for bad in (
            "../model.ply",
            "/tmp/f.ply",
            "A.PT",
            "a.safetensors",
            "a.json",
            "link/../view.png",
            "gt.ply",
        ):
            version = self._version()
            path = self._output(version)
            (path.parent / "completed.json").write_text(
                json.dumps(
                    dict(id=version["id"], exit=0, files=[dict(path=bad, bytes=1, sha256="a" * 64)])
                )
            )
            self.h.reconstruction_tick()
            self.assertEqual(self._result(version)["status"], "failed")
        self.assertFalse(self.snap()["decision"])

    def test_T58_model_command_and_explicit_selection(self):
        for code in (0, 3):
            version = self._version()
            args = [
                sys.executable,
                "-EsB",
                str(self.h.resources / "reconstruct.py"),
                "--output",
                str(self._output(version)),
                "--include",
                "pred*.ply",
                "--",
                sys.executable,
                "-IB",
                "-c",
                "from pathlib import Path;import os,sys;p=Path(sys.argv[1]);"
                "assert os.environ['YANXU_OUTPUT_DIR']==str(p);"
                f"(p/'pred.ply').write_bytes({CLOUD!r});(p/'extra.ply').write_bytes({CLOUD!r});"
                f"sys.exit({code})",
                "{output}",
            ]
            proc = subprocess.run(args, capture_output=True, timeout=10, cwd=self.tmp)
            self.assertEqual(proc.returncode, code, proc.stderr)
            self.h.reconstruction_tick()
            row = self._result(version)
            self.assertEqual(row["status"], "ready" if code == 0 else "failed")
            self.assertEqual(row["count"], int(code == 0))

    def test_T59_output_approval_rolled_back(self):
        old = self._version()
        self._submit_cloud(old)
        new = self._version(old)
        d = self._submit_cloud(new)
        with patch.object(self.h, "_after_review", side_effect=RuntimeError("rollback")):
            with self.assertRaises(RuntimeError):
                self._accept_output(d)
        self.h.reconstruction_tick()
        self.assertEqual(self._result(new)["status"], "ready")
        self.assertTrue((self._output(old) / "depth.pgm").is_file())

    def test_T60_changed_identity_even_when_content_is_identical(self):
        first = self._version()
        self._submit_cloud(first)
        new = self._version(first)
        d = self._submit_cloud(new)
        self._accept_output(d)
        old = self._output(first) / "pred/场景 A.ply"
        replacement = self._output(first) / "new.ply"
        replacement.write_bytes(old.read_bytes())
        replacement.replace(old)
        self.h.reconstruction_tick()
        self.assertEqual(self._result(new)["status"], "blocked")
        self.assertEqual(old.read_bytes(), CLOUD)
        self.assertTrue((self._output(first) / "depth.pgm").exists())

    def test_T61_interrupted_delete_resumes_exact_files(self):
        first = self._version()
        self._submit_cloud(first, True)
        new = self._version(first)
        d = self._submit_cloud(new)
        self._accept_output(d)
        unlink = os.unlink
        calls = []

        def power_cut(name, **args):
            calls.append(name)
            if len(calls) == 2:
                raise InterruptedTest()
            unlink(name, **args)

        class InterruptedTest(Exception):
            pass

        with patch.object(reconstruction_files.os, "unlink", side_effect=power_cut):
            with self.assertRaises(InterruptedTest):
                self.h.reconstruction_tick()
        self.assertEqual(self._result(new)["status"], "cleaning")
        self.assertEqual(self._result(new)["deleting"], d["signature"])
        # 第二个文件在服务私有区待删除，原路径现在是另一个文件。
        added = self._output(first) / "pred/场景 A.ply"
        added.write_bytes(b"new file after interruption")
        self.h = engine.Hub(self.s, self.h.resources, True)
        self.h.reconstruction_tick()
        self.assertEqual(added.read_bytes(), b"new file after interruption")
        self.assertFalse(list(self._output(first).parent.glob("retiring_*")))
        self.assertTrue((self._output(first) / "model.pth").exists())
        self.assertEqual(self._result(new)["status"], "current")
        self.assertEqual(self._result(new)["removed"], d["details"]["bytes"])

    def test_T62_unlink_problem_requires_new_confirmation(self):
        old = self._version()
        self._submit_cloud(old)
        new = self._version(old)
        d = self._submit_cloud(new)
        self._accept_output(d)
        with patch.object(reconstruction_files.os, "unlink", side_effect=PermissionError()):
            self.h.reconstruction_tick()
        self.assertEqual(self._result(new)["status"], "blocked")
        self.h.reconstruction_tick()
        self.assertTrue((self._output(old) / "pred/场景 A.ply").exists())
        again = self.call(
            "reconstruction.review", dict(id=new["id"], revision=self._result(new)["revision"])
        )
        self._accept_output(again)
        self.h.reconstruction_tick()
        self.assertEqual(self._result(new)["status"], "current")
        self.assertFalse(list(self._output(old).parent.glob("retiring_*")))
        self.assertEqual(self._result(old)["status"], "cleaned")

    def test_T63_controlled_model_output_requires_valid_worker_receipt(self):
        self.project()
        idea = self.idea()
        variant = self.variant(idea)
        self.call("control.start")
        script = (
            "import json,os\nfrom pathlib import Path\n"
            "out=Path(os.environ['YANXU_OUTPUT_DIR'])\n"
            "assert list(out.iterdir()) == [out / 'sample.ply']\n"
            "assert not Path('/home').exists() and not Path('/mnt').exists()\n"
            f"(out/'sample.ply').write_bytes({CLOUD!r})\n"
            "print(json.dumps({'metrics':{'distance':0.03}}))\n"
        )

        def run(code):
            nonlocal variant
            variant = self.save(variant, {"main.py": code})
            rnd = self.plan(variant, evaluation_files=["sample.ply"])
            self.enqueue(rnd, all=True)
            task = self.finish()["task"][-1]
            self.h.reconstruction_tick()
            version = self.snap()["reconstruction"][-1]
            self.assertEqual(version["id"], task["reconstruction"])
            return task, version

        t, first = run(script)
        self.assertEqual((t["status"], first["status"]), ("succeeded", "ready"), t["reason"])
        original = self._output(first) / "sample.ply"
        self.assertEqual(original.read_bytes(), CLOUD)
        self.assertEqual(list(self._output(first).iterdir()), [original])
        self._accept_output(self.snap()["decision"][-1])
        self.h.reconstruction_tick()
        t, bad = run(script + "raise RuntimeError('crash')\n")
        self.assertEqual((t["status"], bad["status"]), ("failed", "failed"))
        self.assertTrue(original.exists())
        t, good = run(script + "# second valid model\n")
        self.assertEqual(good["series"], first["series"])
        self.assertEqual(good["status"], "ready")
        self.assertTrue(original.exists())
        d = self.snap()["decision"][-1]
        self.assertEqual([x["id"] for x in d["details"]["older"]], [first["id"]])
        self._accept_output(d)
        self.h.reconstruction_tick()
        self.assertFalse(original.exists())
        self.assertEqual((self._output(good) / "sample.ply").read_bytes(), CLOUD)
        self.assertTrue((self._output(bad) / "sample.ply").exists())
        for t in self.snap()["task"]:
            self.assertTrue((self.s.root / t["path"] / "stdout").is_file())
            self.assertTrue((self.s.root / t["path"] / "src/main.py").is_file())
        self.assertEqual(self.snap()["task"][0]["metrics"], {"distance": 0.03})

    def test_T64_controlled_undeclared_or_invalid_output(self):
        self.project()
        v = self.variant(self.idea())
        for paths in (
            ["model.pt"],
            ["a.png", "A.PNG"],
            ["dir/a.png"],
            ["inputs.ply"],
            ["a.png"] * 33,
        ):
            a = dict(demo.fixture_round(v), evaluation_files=paths)
            self.expect("INVALID", lambda: self.call("round.propose", a))
        self.call("control.start")
        self.enqueue(self.plan(v), all=True)
        self.assertEqual(self.finish()["task"][-1]["status"], "succeeded")
        self.h.reconstruction_tick()
        self.assertFalse(self.snap()["reconstruction"])
        # 缺少约定输出，即使原程序返回有效指标，也不应申请清理。
        self.enqueue(self.plan(v, evaluation_files=["scene.ply"]), all=True)
        self.assertEqual(self.finish()["task"][-1]["status"], "succeeded")
        self.h.reconstruction_tick()
        self.assertEqual(self.snap()["reconstruction"][0]["status"], "failed")
        self.assertFalse(any(d["type"] == "reconstruction" for d in self.snap()["decision"]))

    def test_T65_idea_request_and_paired_desktop_confirmation(self):
        self.project(empty=True)
        a = self.idea()
        b = self.idea("隔离组")
        self.attach_desktop()
        self.sync.sync()
        bridge = Bridge(self.h, self.t3)
        session = self.desktop_session()
        keys = {v["idea"]: self.work.created[v["thread"]]["key"] for v in self.snap()["binding"]}

        def prepare(idea, **params):
            args = dict(action="reconstruction.prepare", params=params)
            return t3_socket.execute(self.h, dict(op="research", key=keys[idea], args=args))["data"]

        source = dict(model="点云模型", dataset="合成", split="只读样例")
        self.expect("SCOPE_DENIED", lambda: prepare(None, **source))
        v1 = prepare(a["id"], **source)
        self.expect("SCOPE_DENIED", lambda: prepare(b["id"], series=v1["id"]))
        self._submit_cloud(v1)
        v2 = prepare(a["id"], series=v1["series"])
        d = self._submit_cloud(v2)
        self.assertFalse(self.snap()["task"])
        self.expect(
            "SCOPE_DENIED",
            lambda: t3_socket.execute(
                self.h,
                dict(
                    op="research",
                    key=keys[a["id"]],
                    args=dict(
                        action="decision.apply",
                        params=self._decision_args(d, REPLACE_OUTPUT),
                    ),
                ),
            ),
        )
        with self.tx(True) as c:
            row = c.update(
                c.items("delivery", decision=d["id"])[0], status="sent", run="output_review"
            )
            payload = bridge.payload(c, d, row)
        answer = dict(
            choice=REPLACE_OUTPUT, answeredAt=storage.now(), answeredBySession=session["sessionId"]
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
        self.h.reconstruction_tick()
        self.assertEqual(self._result(v2)["status"], "current")
        self.assertEqual(self._result(v1)["status"], "cleaned")
        self.assertEqual(self.snap()["decision"][-1]["via"], "t3-desktop")
        self.assertFalse(self.snap()["wake"])

    def test_T66_restored_copy_cannot_replay_delete(self):
        first = self._version()
        self._submit_cloud(first)
        next_version = self._version(first)
        self._accept_output(self._submit_cloud(next_version))
        destination = self.tmp / "restored"
        path = self.tmp / "archive.zip"
        meta = backup.snapshot(self.s, path)
        backup.restore(path, destination, meta["sha256"], 80 << 20)
        restored = storage.Store(
            destination, 80 << 20, (self.h.resources / "migrations/001.sql").read_text()
        )
        second_hub = engine.Hub(restored, self.h.resources, True)
        second_hub.reconstruction_tick()
        saved = second_hub.snapshot(self.user, self.p)
        self.assertEqual([r["status"] for r in saved["reconstruction"]], ["preserved", "preserved"])
        self.assertFalse(any(d["status"] == "pending" for d in saved["decision"]))
        self.h.reconstruction_tick()
        self.assertFalse((self._output(first) / "depth.pgm").exists())
        self.assertTrue((destination / first["path"] / "depth.pgm").is_file())

    def test_T67_larger_outputs_release_allocated_space(self):
        first = self._version()

        def write_ply(folder):
            with (folder / "large.ply").open("wb") as f:
                f.write(CLOUD.replace(b"vertex 1", b"vertex 1048577"))
                for _ in range(16):
                    f.write(b"1 2 3\n" * 65536)

        self._submit_cloud(first, extra=write_ply)
        new = self._version(first)
        d = self._submit_cloud(new)
        self._accept_output(d)
        before = storage.disk_used(self._output(first))
        self.h.reconstruction_tick()
        after = storage.disk_used(self._output(first))
        self.assertGreaterEqual(before - after, 6 << 20)
        self.assertEqual(after, 0)
        self.assertGreater(self._result(new)["removed"], 6 << 20)

    def test_T68_parameter_ply_and_ground_truth_not_eligible(self):
        first = self._version()
        self._submit_cloud(first)
        second = self._version(first)
        with self.assertRaises(ValueError):
            with reconstruction_output(self._output(second)) as folder:
                (folder / "point_cloud.ply").write_bytes(
                    b"ply\nproperty float f_dc_0\nproperty float opacity\nproperty float scale_0\nproperty float rot_0\nend_header\n"
                )
        self.h.reconstruction_tick()
        self.assertEqual(self._result(second)["status"], "failed")
        third = self._version(first)
        with self.assertRaises(ValueError):
            with reconstruction_output(self._output(third)) as folder:
                (folder / "真值.ply").write_bytes(CLOUD)
        self.h.reconstruction_tick()
        self.assertTrue((self._output(first) / "depth.pgm").exists())
        self.assertEqual(self._result(third)["status"], "failed")
