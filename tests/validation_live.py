"""真实服务与 CPU 隔离执行器的独立验证，不连接付费模型。"""

from pathlib import Path
import os
import time
import subprocess
import tempfile
import sys
import json
from server import host, storage, demo
from tests.desktop_live import Trial
from tests.offline_host import LAB, BASE


def main():
    os.umask(0o077)
    assert os.getuid() and (LAB / ".research-tests").is_file() and not LAB.is_symlink()
    from server.disk_policy import test_headroom
    assert test_headroom()>(128<<20)
    with tempfile.TemporaryDirectory(prefix="validation-", dir=LAB) as tmp:
        root = Path(tmp)
        trial = Trial(root)
        proc = subprocess.Popen(
            [
                sys.executable,
                "-EsB",
                "research.py",
                "serve",
                "--autonomous",
                "--root",
                tmp,
                "--localhost",
                "--port",
                str(trial.port),
                "--t3-port",
                "0",
                "--budget-mib",
                "100",
            ],
            cwd=BASE,
            stdout=subprocess.DEVNULL,
        )
        try:
            for _ in range(60):
                if (root / "state/control.sock").exists():
                    break
                assert proc.poll() is None
                time.sleep(0.25)
            trial.request("/api/local-session", {})

            def cmd(action, project=None, **args):
                return trial.request(
                    "/api/command",
                    dict(
                        action=action,
                        project=project,
                        args=args,
                        request_id=storage.uid("test"),
                    ),
                )["data"]

            preview = cmd("import.preview", source="@fixture")
            p = cmd(
                "project.create",
                name="自主验证样例",
                goal="核验",
                source="@fixture",
                signature=preview["signature"],
                paper="合成",
                confirmed=True,
                skip=True,
            )["id"]
            i = cmd(
                "idea.propose", p, name="测试", goal="独立核验", paragraphs=["合成 CPU"]
            )
            v = cmd(
                "variant.create", p, name="测试", idea=i["id"], revision=i["revision"]
            )
            a = demo.fixture_round(v, strengths=[1.0])
            first = cmd("round.propose", p, **a)
            assert cmd("round.propose", p, **a)["id"] == first["id"]
            for _ in range(75):
                s = trial.request("/api/state")
                if s["task"][0]["status"] == "succeeded":
                    break
                time.sleep(0.4)
            assert not s["decision"] and s["autonomous"] and len(s["task"]) == 1
            assert s["task"][0]["status"] == "succeeded", s["task"][0]["reason"]
            print(
                json.dumps(
                    dict(
                        executions=len(s["task"]),
                        decisions=len(s["decision"]),
                        notifications=len(s["notifications"]),
                        hours=s["idea"][0]["meter"]["remaining"],
                        load=s["validation_policy"]["load"],
                        cpu_seconds=s["task"][0]["seconds"],
                        gpu_live=False,
                    )
                )
            )
        finally:
            if proc.poll() is None:
                if (root / "state/control.sock").exists():
                    host.local_call(root, "stop")
                else:
                    proc.terminate()
                proc.wait(25)


if __name__ == "__main__":
    main()
