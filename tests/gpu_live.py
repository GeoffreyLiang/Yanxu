"""Opt-in, isolated RTX acceptance. Never accesses real research, model credentials or networks."""

from pathlib import Path
import tempfile
import os
import time
import json
import argparse
from server import storage, host, gpu_live, demo
from server.engine import Hub
from server.disk_policy import test_headroom
from tests.offline_host import LAB, BASE

SCRIPT = """import json,os,sys,time,signal,torch
assert not any(os.path.exists(k) for k in ('/home','/mnt','/etc/passwd','/root'))
assert torch.cuda.is_available()
mode=sys.argv[1]
x=torch.arange(64,device='cuda',dtype=torch.float32)/64
w=torch.zeros((),device='cuda',requires_grad=True)
if mode=='train':
    for n in range(16):
        loss=((w*x-2*x)**2).mean()
        loss.backward()
        with torch.no_grad():
            w-=.3*w.grad
            w.grad.zero_()
    assert w.item()>1.8
    torch.save(w.detach(),os.environ['YANXU_CHECKPOINT'])
    value=w.item()
elif mode in ('infer','eval','hold'):
    with torch.inference_mode():
        # Hold a live CUDA context, with repeated work throughout the overlap.
        begin=time.time()
        until=begin+{'infer':5.,'eval':7.,'hold':25.}[mode]
        while time.time()<until:
            assert (x*2).sum().item()==63.
            time.sleep(.025)
        value=(x*2).sum().item()
        assert value==63.
        print(json.dumps({'metrics':{'cuda':1,'value':value,'from':begin,'to':time.time()}}))
        sys.exit(0)
elif mode=='over':
    if os.getenv("YANXU_RESUME"):
        w=torch.load(os.environ["YANXU_RESUME"],weights_only=True)
        assert w.is_cuda and w.item()>1.
        print(json.dumps({"metrics":{"cuda":1,"resumed":w.item()}}))
        sys.exit(0)
    history=[]
    y=x+.03
    for j in range(9):
        train=((x*w-x*2)**2).mean()
        train.backward()
        with torch.no_grad():
            w-=.15*w.grad
            w.grad.zero_()
            history.append(dict(protocol="test-mse",split="validation",train=train.item(),val=((y*w-y*2)**2).mean().item(),score=w.item(),checkpoint=str(j)))
    torch.save(w.detach(),os.environ["YANXU_CHECKPOINT"])
    with open(os.environ["YANXU_HISTORY"],"w") as f:
        json.dump(dict(best_checkpoint="8",history=history,answered=False,gap="synthetic",benefit="synthetic",stop="one step",extra=.002),f)
    signal.signal(signal.SIGTERM,signal.SIG_IGN)
    while True:
        (x+1).sum().item()
        time.sleep(.01)
else:
    raise ValueError(mode)
print(json.dumps({'metrics':{'cuda':1,'value':value,'peak':torch.cuda.max_memory_allocated()}}))
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-rtx-test", action="store_true", required=True)
    parser.parse_args()
    os.umask(0o077)
    assert (
        os.getuid() != 0
        and (LAB / ".research-tests").is_file()
        and not LAB.is_symlink()
        and test_headroom() > 256 << 20
    )
    card = gpu_live.profile()
    assert not list(gpu_live.driver_handles())
    with tempfile.TemporaryDirectory(dir=LAB, prefix="gpu-live-") as tmp:
        root = Path(tmp)
        st = storage.Store(root, 200 << 20, (BASE / "migrations/001.sql").read_text())

        def service():
            h = Hub(
                st, BASE, host.cpu_check(BASE / "fixtures/original"), autonomous=True
            )
            gpu_live.configure(h, card["key"])
            assert h.gpu_profile
            return h

        h = service()
        user = dict(role="human", actor="gpu-qa")
        pid = None

        def cmd(action, **args):
            return h.command(
                user,
                dict(
                    action=action, args=args, request_id=storage.uid("qa"), project=pid
                ),
            )

        def checked(s):
            return {
                k: s.get(k)
                for k in (
                    "name",
                    "status",
                    "reason",
                    "metrics",
                    "seconds",
                    "exit",
                    "log",
                )
            }

        preview = cmd("import.preview", source="@fixture")
        pid = cmd(
            "project.create",
            name="GPU 验收",
            source="@fixture",
            goal="合成",
            paper="合成",
            skip=True,
            confirmed=True,
            signature=preview["signature"],
        )["id"]

        def setup(name):
            i = cmd("idea.propose", name=name, goal="验收", paragraphs=["测试"])
            v = cmd("variant.create", idea=i["id"], name="GPU", revision=i["revision"])
            return cmd(
                "variant.save",
                id=v["id"],
                revision=v["revision"],
                changes={"main.py": SCRIPT},
                reason="synthetic",
            )

        a, b, third = setup("A"), setup("B"), setup("C")

        def propose(v, mode, n, seconds=30):
            args = dict(
                demo.fixture_round(v, strengths=[1.0]),
                device="gpu",
                purpose={
                    "infer": "inference",
                    "eval": "evaluation",
                    "hold": "evaluation",
                }.get(mode, "training"),
                hours=seconds / 3600,
                timeout=seconds,
                seconds_budget=seconds,
                memory_mib=1024,
                checkpoint_mib=2,
                seed=n,
                protocol="test-mse",
                evidence_policy=dict(
                    window=3, delta=0.00001, metric="score", higher=True
                ),
                name=mode + str(n),
                command=["main.py", mode],
            )
            r = cmd("round.propose", **args)
            assert r["status"] == "authorized", r.get("reason")
            assert cmd("round.propose", **args)["id"] == r["id"]

        propose(a, "train", 1)
        propose(a, "eval", 2)
        h.load = dict(
            at=time.time(),
            scopes=[dict(scope="test", cpu=1, memory=1, cpus=16, ram_mib=8192)],
        )
        h.tick()
        propose(b, "infer", 3)
        seen = set()

        max_contexts = 0

        def wait(n, restart=False):
            nonlocal h, max_contexts
            deadline = time.monotonic() + 65
            while time.monotonic() < deadline:
                h.load["at"] = time.time()
                h.tick()
                with st.tx() as db:
                    c = h.sysctx(db, pid)
                    rows = c.items("task")
                    jobs = c.items("gpu_job")
                    active = [j for j in jobs if j["status"] != "closed"]
                    if len(active) > 1:
                        assert all(
                            j["mode"] == "shared"
                            and j["kind_name"] in ("inference", "evaluation")
                            for j in active
                        )
                        assert len(active) <= h.gpu_sharing["max_jobs"]
                        assert len({j["cohort"] for j in active}) == 1
                        max_contexts = max(
                            max_contexts, len(list(gpu_live.driver_handles()))
                        )
                    for r in rows:
                        key = r["name"], r["status"], r["reason"]
                        if key not in seen:
                            print(key, flush=True)
                            seen.add(key)
                        if r["status"] == "failed" and not (
                            r["name"].startswith(("over", "hold"))
                            and r["failure"] == "timeout"
                        ):
                            raise RuntimeError(checked(r))
                    if (
                        restart
                        and len(active) == 2
                        and all(j["status"] == "running" for j in active)
                    ):
                        new = service()
                        new.load = h.load
                        new.processes = h.processes
                        h = new
                        restart = False
                    if len(jobs) == n and all(j["status"] == "closed" for j in jobs):
                        assert not restart
                        return rows, jobs
                time.sleep(0.16)
            raise RuntimeError("GPU task timeout")

        rows, jobs = wait(3, True)
        assert [j["idea"] for j in jobs] == [a["idea"], b["idea"], a["idea"]]
        assert all(t["metrics"]["cuda"] == 1 for t in rows)
        assert jobs[0]["mode"] == "exclusive"
        assert min(j["start"] for j in jobs[1:]) >= jobs[0]["released"]
        overlap = min(t["metrics"]["to"] for t in rows[1:]) - max(
            t["metrics"]["from"] for t in rows[1:]
        )
        assert (
            overlap > 0 and jobs[1]["released"] < jobs[2]["start"] + jobs[2]["elapsed"]
        )
        print("Physical shared CUDA overlap (s)", overlap, flush=True)
        # Seed a nearly exhausted account in this temporary test DB only.
        with st.tx(True) as db:
            c = h.sysctx(db, pid)
            c.create(
                "probe",
                dict(
                    idea=b["idea"],
                    simulated=False,
                    status="closed",
                    charged=28800 - 8 - jobs[1]["charged"],
                    synthetic=True,
                ),
            )
        propose(b, "over", 4, 60)
        propose(a, "infer", 5)
        rows, jobs = wait(5)
        assert (
            jobs[3]["seconds"] == 8
            and jobs[3]["outcome"] == "timeout"
            and jobs[3]["charged"] == 8
        ), jobs[3]
        assert jobs[4]["start"] >= jobs[3]["released"]
        assert (st.root / rows[3]["path"] / "output/best.pt").stat().st_size > 0
        state = h.snapshot(user, pid)
        assert (
            len(state["decision"]) == 1
            and state["decision"][0]["type"] == "continuation"
        ), state["notifications"]
        d = state["decision"][0]
        cmd(
            "decision.apply",
            id=d["id"],
            revision=d["revision"],
            signature=d["signature"],
            decision="approve",
        )
        rows, jobs = wait(6)
        assert jobs[-1]["extension"] == d["id"] and rows[-1]["metrics"]["resumed"] > 1
        propose(a, "over", 7, 60)
        for _ in range(55):
            h.load["at"] = time.time()
            h.tick()
            running = h.snapshot(user, pid)["task"][-1]
            if running["status"] == "running" and list(gpu_live.driver_handles()):
                cmd(
                    "run.stop",
                    scope="task",
                    id=running["id"],
                    revision=running["revision"],
                )
                break
            time.sleep(0.15)
        else:
            raise RuntimeError("cancel test never acquired GPU")
        rows, jobs = wait(7)
        assert rows[-1]["status"] == "cancelled" and jobs[-1]["charged"] < 60
        propose(a, "hold", 8)
        propose(third, "eval", 9)
        for _ in range(80):
            h.load["at"] = time.time()
            h.tick()
            running = h.snapshot(user, pid)["task"][-2:]
            if (
                all(t["status"] == "running" for t in running)
                and len(list(gpu_live.driver_handles())) >= 2
            ):
                cmd(
                    "run.stop",
                    scope="task",
                    id=running[0]["id"],
                    revision=running[0]["revision"],
                )
                propose(a, "train", 10)
                propose(third, "infer", 11)
                break
            time.sleep(0.12)
        else:
            raise RuntimeError("two active CUDA contexts not observed")
        rows, jobs = wait(11)
        assert rows[7]["status"] == "cancelled" and rows[8]["status"] == "succeeded"
        cancelled, survivor = [
            next(j for j in jobs if j["task"] == t["id"]) for t in rows[7:9]
        ]
        assert cancelled["released"] < survivor["start"] + survivor["elapsed"]
        assert (
            jobs[9]["mode"] == "exclusive" and jobs[9]["start"] >= survivor["released"]
        )
        assert jobs[10]["start"] >= jobs[9]["released"]
        # Three simultaneous tasks in a single Idea share the same final 14 seconds.
        with st.tx(True) as db:
            c = h.sysctx(db, pid)
            before = round(gpu_live.account(c, a["idea"])["remaining"] * 3600)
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
        for n in range(12, 16):
            propose(a, "hold", n)
        rows, jobs = wait(14)
        triple = jobs[11:]
        billed = round(h.snapshot(user, pid)["idea"][0]["meter"]["used"] * 3600) - (
            28800 - 14
        )
        assert max_contexts == 3 and len(triple) == 3
        assert all(j["outcome"] == "timeout" for j in triple)
        assert billed == 14 and sum(j["charged"] for j in triple) > 2 * billed
        assert rows[-1]["status"] == "queued"
        propose(b, "infer", 6)
        h.tick()
        s = h.snapshot(user, pid)
        assert s["idea"][1]["meter"]["remaining"] == 0
        assert (
            len(s["gpu_job"]) == 14
            and len(s["decision"]) == 1
            and s["task"][-1]["status"] == "queued"
        )
        assert not list(gpu_live.driver_handles())
        proof = dict(
            device=card["name"],
            driver=card["driver"],
            profile=card["key"],
            gpu="physical",
            isolated=True,
            test_budget_seconds=8,
            seeded_remaining=True,
            remaining=0,
            decisions=1,
            decision_type="synthetic_continuation",
            reopened_hub=True,
            manual_cancel=True,
            shared_cancel=True,
            simultaneous_cuda_processes=max_contexts,
            same_idea_raw_seconds=sum(j["charged"] for j in triple),
            same_idea_billed_seconds=billed,
            overlap_seconds=overlap,
            queue=[
                dict(
                    idea={a["idea"]: "A", b["idea"]: "B", third["idea"]: "C"}[
                        j["idea"]
                    ],
                    **{
                        k: j[k]
                        for k in (
                            "mode",
                            "kind_name",
                            "memory_mib",
                            "charged",
                            "elapsed",
                            "seconds",
                            "outcome",
                            "start",
                            "released",
                        )
                    },
                )
                for j in jobs
            ],
            results=[checked(t) for t in rows],
        )
        (BASE / "outputs/gpu-sharing-live.json").write_text(
            json.dumps(proof, ensure_ascii=False, indent=2)
        )
        print(
            "PASS RTX live train/infer; no preemption; forced stop; release; exhaustion",
            flush=True,
        )


if __name__ == "__main__":
    main()
