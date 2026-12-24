"""Synthetic native hardware tests. No production credentials or research data."""

import argparse
import contextlib
import json
import os
import tempfile
import time
from pathlib import Path
from server import storage, gpu_live, demo, meter
from server.engine import Hub
from server.win_sandbox import prepare_runtime, private_root

BASE = Path(__file__).resolve().parents[1]
CONFIG = json.loads((BASE / "local.json").read_text(encoding="utf-8-sig"))
if CONFIG.get("platform") != "windows":
    raise RuntimeError("Run install-windows.ps1 first")
HOME = Path(CONFIG["root"]).parent
(BASE / "outputs/win-native").mkdir(parents=True, exist_ok=True)
CPU = HOME / "environments/cpu"
GPU = HOME / "environments/gpu"
LAB = Path(CONFIG["test_root"])
SCRIPT = """import json, os, time, sys
from pathlib import Path
mode=sys.argv[1]
src=Path.cwd()
try:(src.parent/'job.json').read_bytes()
except (PermissionError,FileNotFoundError):pass
else:raise RuntimeError('metadata visible')
for p in (src/'main.py',src.parent/'job.json',src.parent.parent/'other.py'):
    try:
        with p.open('ab') as f: f.write(b'forbidden')
    except (PermissionError,FileNotFoundError):pass
    else:raise RuntimeError("unexpected host write")
if mode=='cpu':
    import numpy as np,scipy, open3d as o3d
    cloud=o3d.geometry.PointCloud()
    cloud.points=o3d.utility.Vector3dVector(np.zeros((128,3)))
    out=Path(os.environ['YANXU_OUTPUT_DIR'])
    for k in range(40):
        (out/(str(k)+'.bin')).write_bytes(b'a'*(2<<20 if not k else 12))
    result=dict(cpu=os.cpu_count(),points=len(cloud.points))
elif mode=='slow':
    time.sleep(60)
    result={}
else:
    import torch
    assert torch.cuda.is_available()
    x=torch.arange(64,device="cuda",dtype=torch.float32)/64
    t=time.time()
    if mode in ('training','finetune'):
        w=torch.zeros((),device='cuda',requires_grad=True)
        if os.getenv("YANXU_RESUME"):
            w=torch.load(os.environ["YANXU_RESUME"],weights_only=True).requires_grad_(True)
            assert w.item()>1.7
        history=[]
        for i in range(16):
            loss=((w*x-2*x)**2).mean()
            loss.backward()
            with torch.no_grad():
                w-=(.18 if mode=='finetune' else .3)*w.grad
                w.grad.zero_()
                history.append(dict(protocol="syn",split="validation",train=loss.item(),val=((w*x-2*x)**2).mean().item(),score=w.item(),checkpoint=str(i)))
        torch.save(w.detach(),os.environ['YANXU_CHECKPOINT'])
        if mode=="finetune" and not os.getenv("YANXU_RESUME"):
            with open(os.environ["YANXU_HISTORY"],"w") as f:
                json.dump(dict(history=history,best_checkpoint="15",answered=False,extra=.0025,gap="synthetic",benefit="synthetic",stop="one run"),f)
            time.sleep(60)
        result=dict(weight=w.item(),resumed=int(bool(os.getenv('YANXU_RESUME'))))
    else:
        until=t+float(sys.argv[2])
        with torch.inference_mode():
            while time.time()<until:
                assert (x*2).sum().item()==63.
                time.sleep(.025)
        result={'cuda':1,'begin':t,'end':time.time()}
print(json.dumps(dict(metrics=result)))
"""


@contextlib.contextmanager
def lab(gpu=True):
    assert os.name == "nt" and LAB.is_dir() and LAB.resolve() == LAB
    prepare_runtime(CPU)
    if gpu:
        prepare_runtime(GPU)
    with tempfile.TemporaryDirectory(
        dir=LAB, prefix="native-", ignore_cleanup_errors=True
    ) as tmp:
        root = Path(tmp)
        private_root(root)
        store = storage.Store(
            root, 512 << 20, (BASE / "migrations/001.sql").read_text(encoding="utf8")
        )
        hub = Hub(store, BASE, True, autonomous=True)
        hub.cpu_runtime = CPU
        if gpu:
            info = gpu_live.profile(GPU)
            gpu_live.configure(hub, info["key"], GPU)
            assert hub.gpu_profile

        def cmd(action, **args):
            return hub.command(
                dict(role="human", actor="native-live"),
                dict(
                    action=action,
                    args=args,
                    request_id=storage.uid("test"),
                    project=pid,
                ),
            )

        pid = None
        preview = cmd("import.preview", source="@fixture")
        pid = cmd(
            "project.create",
            name="原生验证",
            goal="合成",
            paper="合成",
            skip=True,
            confirmed=True,
            source="@fixture",
            signature=preview["signature"],
        )["id"]

        def setup(name):
            i = cmd("idea.propose", name=name, goal="合成", paragraphs=["测试"])
            v = cmd(
                "variant.create", idea=i["id"], name="原生验证", revision=i["revision"]
            )
            return cmd(
                "variant.save",
                id=v["id"],
                revision=v["revision"],
                changes={"main.py": SCRIPT},
                reason="合成测试",
            )

        try:
            yield hub, pid, cmd, setup
        finally:
            for process in list(hub.processes.values()):
                if process.poll() is None:
                    try:
                        with store.tx() as db:
                            for t in hub.sysctx(db, pid).items("task"):
                                if t["status"] in ("leased", "running"):
                                    (root / t["path"] / "stop").touch()
                        process.wait(15)
                    except Exception:
                        pass


def run(with_gpu):
    with lab(with_gpu) as (hub, pid, cmd, setup):
        a, b = setup("一"), setup("二")
        count = 0

        def submit(v, mode, duration=6, timeout=45, **kwargs):
            nonlocal count
            count += 1
            cpu = mode in ("cpu", "slow")
            args = dict(
                demo.fixture_round(v, strengths=[1.0]),
                command=["main.py", mode, str(duration)],
                name=mode + str(count),
                device="cpu" if cpu else "gpu",
                seed=count,
                timeout=timeout,
                seconds_budget=timeout,
                checkpoint_mib=2,
                memory_mib=1024,
                purpose="validation" if cpu else mode,
                hours=timeout / 3600,
            )
            if mode == "cpu":
                args.update(output_files=[str(i) + ".bin" for i in range(40)])
            args.update(kwargs)
            r = cmd("round.propose", **args)
            assert r["status"] == "authorized", r
            return r["task_ids"][0]

        seen = {}

        def wait(keys, active=False, timeout=90):
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                hub.load = dict(
                    at=time.time(),
                    scopes=[
                        dict(
                            scope="Windows",
                            cpu=3,
                            memory=20,
                            cpus=os.cpu_count(),
                            ram_mib=64000,
                        )
                    ],
                )
                hub.tick()
                with hub.store.tx() as db:
                    c = hub.sysctx(db, pid)
                    records = [c.get(k, "task") for k in keys]
                    jobs = [c.get(t["gpu_job"]) for t in records if t.get("gpu_job")]
                    for t in records:
                        if seen.get(t["id"]) != (t["status"], t["reason"]):
                            print(t["name"], t["status"], t["reason"], flush=True)
                            seen[t["id"]] = (t["status"], t["reason"])
                        if t["status"] == "failed" and t["failure"] != "timeout":
                            raise RuntimeError(
                                (hub.store.root / t["path"] / "stderr").read_text()[
                                    -800:
                                ],
                                json.loads(
                                    (
                                        hub.store.root / t["path"] / "result.json"
                                    ).read_text()
                                ).get("error"),
                            )
                    running = [j for j in c.items("gpu_job") if j["status"] != "closed"]
                    if len(running) > 1:
                        assert len(running) <= 3 and all(
                            j["mode"] == "shared" for j in running
                        )
                    if (
                        active
                        and all(t["status"] == "running" for t in records)
                        and all(j["status"] == "running" for j in jobs)
                    ):
                        return records, jobs
                    if all(
                        t["status"] in ("succeeded", "failed", "cancelled")
                        for t in records
                    ):
                        return records, jobs
                time.sleep(0.12)
            raise RuntimeError("timeout", seen)

        cpu = [submit(a, "cpu"), submit(b, "cpu")]
        wait(cpu, True)
        rows, _ = wait(cpu)
        for t in rows:
            assert (
                t["metrics"]["points"] == 128 and t["metrics"]["cpu"] == os.cpu_count()
            )
            out = hub.store.root / t["path"] / "output"
            assert (out / "0.bin").stat().st_size == 2 << 20 and len(
                list(out.iterdir())
            ) == 40
        t = submit(a, "slow", timeout=3)
        rows, _ = wait([t])
        assert rows[0]["failure"] == "timeout"
        proof = dict(
            cpu=True,
            appcontainer=True,
            logical_cpus=os.cpu_count(),
            cpu_timeout=True,
            files=40,
        )
        if with_gpu:
            keys = [
                submit(a, "inference", 10),
                submit(a, "evaluation", 10),
                submit(b, "inference", 12),
            ]
            rows, jobs = wait(keys, True)
            train = submit(a, "training")
            after = submit(b, "evaluation", 1)
            rows, jobs = wait([*keys, train, after])
            assert all(t["status"] == "succeeded" for t in rows)
            overlap = min(t["metrics"]["end"] for t in rows[:3]) - max(
                t["metrics"]["begin"] for t in rows[:3]
            )
            assert overlap > 0 and jobs[3]["start"] >= max(
                j["released"] for j in jobs[:3]
            )
            assert (
                jobs[3]["mode"] == "exclusive"
                and jobs[4]["start"] >= jobs[3]["released"]
            )
            assert rows[3]["metrics"]["weight"] > 1.7
            used, held = meter.gpu_usage(jobs[:2])
            assert not held and used < sum(j["charged"] for j in jobs[:2])
            proof.update(
                gpu=True,
                device=hub.gpu_profile["name"],
                profile=hub.gpu_profile["key"],
                triple_cuda_overlap=overlap,
                same_idea_seconds=used,
                individual_seconds=[j["charged"] for j in jobs[:2]],
                training_exclusive=True,
            )
            first = submit(a, "evaluation", 40)
            second = submit(b, "inference", 6)
            running, _ = wait([first, second], True)
            cmd("run.stop", scope="task", id=first, revision=running[0]["revision"])
            rows, jobs = wait([first, second])
            assert rows[0]["status"] == "cancelled" and rows[1]["status"] == "succeeded"
            with hub.store.tx(True) as db:
                c = hub.sysctx(db, pid)
                before = round(meter.account(c, a["idea"])["remaining"] * 3600)
                c.create(
                    "probe",
                    dict(
                        idea=a["idea"],
                        simulated=False,
                        status="closed",
                        charged=before - 14,
                        synthetic=True,
                    ),
                )
            triple = [submit(a, "inference", 35) for _ in range(3)]
            fourth = submit(a, "evaluation", 1)
            rows, jobs = wait(triple)
            assert all(t["failure"] == "timeout" for t in rows)
            with hub.store.tx() as db:
                c = hub.sysctx(db, pid)
                assert c.get(fourth)["status"] == "queued"
                assert meter.account(c, a["idea"])["remaining"] == 0
            proof.update(
                cancel_one=True,
                limit=14,
                billed=meter.gpu_usage(jobs)[0],
                raw=sum(j["charged"] for j in jobs),
            )
            with hub.store.tx(True) as db:
                c = hub.sysctx(db, pid)
                before = round(meter.account(c, b["idea"])["remaining"] * 3600)
                c.create(
                    "probe",
                    dict(
                        idea=b["idea"],
                        simulated=False,
                        status="closed",
                        charged=before - 12,
                        synthetic=True,
                    ),
                )
            finetune = submit(
                b,
                "finetune",
                timeout=60,
                protocol="syn",
                evidence_policy=dict(
                    window=3, delta=0.000001, metric="score", higher=True
                ),
            )
            rows, jobs = wait([finetune])
            assert (
                rows[0]["failure"] == "timeout"
                and jobs[0]["charged"] == 12
                and jobs[0]["mode"] == "exclusive"
            )
            with hub.store.tx() as db:
                c = hub.sysctx(db, pid)
                pending = c.items("decision", type="continuation", status="pending")
                assert len(pending) == 1, c.items("notice", idea=b["idea"])
                d = pending[0]
            cmd(
                "decision.apply",
                id=d["id"],
                signature=d["signature"],
                revision=d["revision"],
                decision="approve",
            )
            with hub.store.tx() as db:
                resumed = hub.sysctx(db, pid).items("task", extension=d["id"])[0]
            rows, jobs = wait([resumed["id"]])
            assert (
                rows[0]["metrics"]["resumed"] == 1 and jobs[0]["extension"] == d["id"]
            )
            proof.update(
                resumed=True, finetune_timeout=12, continuation_limit=jobs[0]["seconds"]
            )
        print(json.dumps(proof))
        (
            BASE / "outputs/win-native" / ("cuda.json" if with_gpu else "cpu.json")
        ).write_text(json.dumps(proof, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gpu", action="store_true")
    run(parser.parse_args().gpu)
