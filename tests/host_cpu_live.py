"""Run real scientific Python on synthetic inputs in a private, disposable WSL test root."""

import json
import os
import tempfile
import time
import subprocess
import sys
from pathlib import Path
from server import host, storage, demo
from tests.offline_host import LAB, BASE
from tests.desktop_live import Trial

SCRIPT = """import os,numpy as np, scipy, open3d as o3d, sys, resource, json
from scipy.spatial import cKDTree
from pathlib import Path
import time
assert not Path('/dev/dxg').exists()
assert not Path('/mnt/e').exists()
assert resource.getrlimit(resource.RLIMIT_AS)[0]==resource.RLIM_INFINITY
assert resource.getrlimit(resource.RLIMIT_CPU)[0]==resource.RLIM_INFINITY
points=np.random.default_rng(1).random((1000,3))
cloud=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
k=cKDTree(points)
assert len(k.query(points,k=2)[0])==len(cloud.points)
tmp=Path('/tmp/check')
tmp.write_bytes(bytes(34<<20))
out=Path(os.environ['YANXU_OUTPUT_DIR'])
for n in range(40):
    (out/('out-%d.html'%n)).write_bytes(bytes((2<<20) if n==0 else 64))
time.sleep(.75)
print(json.dumps({'metrics':{'cpus':len(os.sched_getaffinity(0)),'points':len(cloud.points),'files':40,
 'file_bytes':(out/'out-0.html').stat().st_size,'tmp_bytes':tmp.stat().st_size,'max_file':resource.getrlimit(resource.RLIMIT_FSIZE)[0]}}))
"""


def main():
    os.umask(0o077)
    assert os.getuid() and (LAB / ".research-tests").is_file() and not LAB.is_symlink()
    with tempfile.TemporaryDirectory(dir=LAB, prefix="cpu-") as tmp:
        root = Path(tmp)
        trial = Trial(root)
        prefix = Path(json.loads((BASE/"local.json").read_text(encoding="utf-8-sig"))["cpu_runtime"]).expanduser()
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
                "auto",
                "--cpu-runtime",
                str(prefix),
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
                name="主机 CPU 验收",
                goal="核验",
                source="@fixture",
                signature=preview["signature"],
                paper="合成",
                confirmed=True,
                skip=True,
            )["id"]
            for name in ("A", "B"):
                i = cmd("idea.propose", p, name=name, goal="核验", paragraphs=["合成"])
                v = cmd(
                    "variant.create", p, name=name, idea=i["id"], revision=i["revision"]
                )
                v = cmd(
                    "variant.save",
                    p,
                    id=v["id"],
                    revision=v["revision"],
                    changes={"main.py": SCRIPT},
                    reason="合成",
                )
                a = dict(
                    demo.fixture_round(v, strengths=[1.0]),
                    timeout=35,
                    seconds_budget=35,
                    output_files=[f"out-{n}.html" for n in range(40)],
                )
                cmd("round.propose", p, **a)
            peak = 0
            for _ in range(140):
                s = trial.request("/api/state")
                peak = max(peak, sum(t["status"] == "running" for t in s["task"]))
                if all(
                    t["status"] in ("succeeded", "failed", "cancelled")
                    for t in s["task"]
                ):
                    break
                time.sleep(0.25)
            assert peak == 2 and len(s["decision"]) == 0
            for t in s["task"]:
                assert t["status"] == "succeeded", (
                    t["reason"],
                    (root / t["path"] / "stderr").read_text()[-400:],
                )
                assert t["metrics"]["cpus"] == len(os.sched_getaffinity(0))
                assert t["metrics"]["file_bytes"] == 2 << 20
            print(
                json.dumps(
                    dict(
                        peak=peak,
                        runtime=s["validation_policy"]["cpu_runtime"],
                        metrics=s["task"][0]["metrics"],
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
