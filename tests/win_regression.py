"""Run the platform-neutral suite and native adaptations on a private sample tree."""

import os
import json
import shutil
import subprocess
import time
from unittest.mock import patch
import sys
import unittest
from tests import test_lab
from tests.win_live import CPU, LAB, BASE
from server.win_sandbox import prepare_runtime
from server import gpu_live, disk_policy
from server.win_ipc import request


class WindowsLab(test_lab.Lab):
    def setUp(self):
        super().setUp()
        self.h.worker_file = BASE / "server/win_worker.py"
        self.h.cpu_runtime = CPU

    def test_GPU_lock_separates_groups_and_training(self):
        path = self.tmp / "gpu.lock"
        with gpu_live.device_lock(path, "a"), gpu_live.device_lock(path, "a"):
            for tag in ("b", None):
                with (
                    self.assertRaises(BlockingIOError),
                    gpu_live.device_lock(path, tag),
                ):
                    pass
        with gpu_live.device_lock(path):
            with self.assertRaises(BlockingIOError), gpu_live.device_lock(path, "a"):
                pass

    def test_GPU_unverified_peer_or_release(self):
        card = dict(uuid="card", free=22000)
        row = dict(uuid="card", baseline=22000)
        self.assertFalse(gpu_live.release_verified(None, row, dict(group=999), card))
        self.assertFalse(
            gpu_live.release_verified(
                None, row, dict(group=os.getpid(), tree_released=True), card
            )
        )
        self.assertFalse(
            gpu_live.release_verified(None, row, {}, dict(card, free=21000))
        )
        self.assertTrue(gpu_live.release_verified(None, row, {}, card))
        child = gpu_live.process(os.getpid())
        self.assertTrue(gpu_live.known_handles([child]))
        self.assertFalse(gpu_live.known_handles([dict(child, start=0)]))

    def test_V21_volume_space_and_reserve(self):
        used = 100 << 30
        with patch(
            "shutil.disk_usage",
            return_value=shutil.disk_usage(self.tmp)._replace(free=80 << 30),
        ):
            self.assertEqual(
                disk_policy.available(self.tmp, None, used, 20 << 30, {})["remaining"],
                60 << 30,
            )
            self.assertEqual(
                disk_policy.available(self.tmp, 120 << 30, used, 20 << 30, {})[
                    "remaining"
                ],
                20 << 30,
            )
            self.assertEqual(
                disk_policy.available(self.tmp, None, used, 100 << 30, {})["remaining"],
                0,
            )

    def test_T20_real_service_restart(self):
        self.autonomous_fixture()
        v = self.save(
            self.variant(dict(id=self.i, revision=1)),
            {
                "main.py": 'import time,json; time.sleep(4); print(json.dumps({"metrics":{"ok":1}}))'
            },
        )
        r = self.propose(v, timeout=30, seconds_budget=30)
        key = r["task_ids"][0]
        (self.s.root / ".yanxu-windows").write_text("test")
        cfg = self.tmp / "qa.json"
        cfg.write_text(
            json.dumps(
                dict(
                    root=str(self.s.root),
                    test_root=str(self.tmp / "companion"),
                    cpu_runtime=str(CPU),
                    gpu_runtime=str(CPU),
                    budget_mib=80,
                    reserve_mib=0,
                    port=0,
                )
            )
        )

        def launch():
            return subprocess.Popen(
                [
                    sys.executable,
                    "-B",
                    "-X",
                    "utf8",
                    "-m",
                    "server.win_host",
                    "serve",
                    "--config",
                    str(cfg),
                ],
                cwd=BASE,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )

        def wait_for(child, state):
            until = time.monotonic() + 25
            while time.monotonic() < until:
                self.assertIsNone(child.poll())
                with self.tx() as c:
                    if c.get(key)["status"] == state:
                        return
                time.sleep(0.08)
            self.fail(self.snap()["task"][0]["reason"])

        child = launch()
        try:
            wait_for(child, "running")
            time.sleep(0.65)
            child.kill()
            child.wait(5)
            child = launch()
            wait_for(child, "succeeded")
            self.assertEqual(self.snap()["task"][0]["metrics"]["ok"], 1)
            self.assertTrue(request(self.s.root / "state/control.pipe", "stop")["ok"])
            self.assertEqual(child.wait(10), 0)
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(5)


def main():
    assert (
        os.name == "nt"
        and LAB == LAB.resolve()
        and (LAB.parent / "environments").is_dir()
    )
    test_lab.TEST_ROOT = LAB
    prepare_runtime(CPU)
    cases = unittest.defaultTestLoader.getTestCaseNames(WindowsLab)
    wanted = [
        name
        for name in cases
        if len(sys.argv) == 1 or name.startswith(tuple(sys.argv[1:]))
    ]
    assert wanted
    suite = unittest.TestSuite(WindowsLab(name) for name in wanted)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        sys.exit(1)


if __name__ == "__main__":
    main()
