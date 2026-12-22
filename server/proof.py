"""只构造合成样本。禁止在正式数据库执行此演示。"""

import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from . import backup, demo, engine, storage, worker, works
from .reports import markdown
from .rules import TERMINAL, require
from .safety import digest_file


def run_demo(store, resources, target, worker_path=None):
    require(not target.exists(), "验收输出必须为新目录")
    target.mkdir(mode=0o700, parents=True)
    with store.tx() as db:
        require(
            not db.execute("SELECT id FROM projects").fetchone(), "只允许在空的验收数据库中运行"
        )
    h = engine.Hub(store, resources, True)
    if worker_path:
        h.worker_file = worker_path
    actor = {"actor": "synthetic_researcher", "role": "human"}
    pid = None

    def run(action, args=None):
        return h.command(
            actor, dict(action=action, project=pid, request_id=storage.uid("demo"), args=args or {})
        )

    def state():
        return h.snapshot(actor, pid)

    def decision(d, parents=None):
        return run(
            "decision.apply",
            dict(
                id=d["id"],
                revision=d["revision"],
                signature=d["signature"],
                decision="approve",
                parents=parents or [],
            ),
        )

    initial = run("import.preview", dict(source="@fixture"))
    p = run("demo.prepare", dict(source="@fixture", confirmed=True, signature=initial["signature"]))
    pid = p["id"]
    s = state()
    d = s["decision"][0]
    choices = [
        dict(
            idea=z["idea"],
            snapshot=z["snapshot"],
            take=["code"] if j == 0 else ["failures"],
            primary=j == 0,
        )
        for j, z in enumerate(d["details"]["parents"])
    ]
    decision(d, choices)
    sources = run("inherited", dict(idea=s["idea"][5]["id"]))
    require(
        len(sources["items"]) == 2 and list(sources["items"][1]["included"]) == ["failures"],
        "继承范围错误",
    )
    v6 = state()["variant"][-1]
    files = run("variant.diff", dict(id=v6["id"]))["all"]
    require("edge.py" in files and "spike.py" not in files, "错误引入经验来源的代码")
    child = run(
        "variant.promote",
        dict(
            id=v6["id"],
            revision=v6["revision"],
            name="几何边界的局部一致性",
            goal="检查边缘保留后的连续性",
        ),
    )
    next_dec = state()["decision"][-1]
    snap = next_dec["details"]["parents"][0]
    decision(
        next_dec, [dict(idea=snap["idea"], snapshot=snap["snapshot"], take=["code"], primary=True)]
    )
    decision(s["decision"][1])
    plan = state()["round"][0]
    run("control.start")
    pol = {"scope": "global", "revision": 0, "changes": {"cpu": 2, "competitive": True}}
    run("policy.patch", {**pol, "signature": run("policy.preview", pol)["signature"]})
    run("experiment.enqueue", dict(round=plan["id"], revision=plan["revision"], all=True))
    end = time.time() + 30
    while time.time() < end:
        h.tick()
        if all(t["status"] in TERMINAL for t in state()["task"]):
            break
        time.sleep(0.1)
    done = state()["task"]
    require(len(done) == 2 and all(t["status"] == "succeeded" for t in done), "隔离实验未完成")
    run("control.end")
    asset = run(
        "asset.register",
        dict(
            name="边缘保留曲率",
            type="algorithm",
            location="edge.py",
            variant=done[0]["variant"],
            commit=done[0]["commit"],
            environment="Python 标准库",
            description="只验证固定合成点的调用与消融",
        ),
    )
    asset = run(
        "asset.status",
        dict(id=asset["id"], revision=asset["revision"], status="runnable", evidence=done[0]["id"]),
    )
    run("round.propose", demo.fixture_round(s["variant"][0], "待研究者决定的下一轮"))
    run(
        "question.ask",
        dict(
            idea=s["idea"][0]["id"],
            title="是否扩大评价样本？",
            context="固定 15 点不足以支持泛化结论。",
            options="保持回归样例、另行提供授权数据",
            recommendation="另建严格的数据划分与评价协议",
        ),
    )
    all_items = [item for w in s["work"] for item in w["plan"]["items"]]
    all_five = run(
        "work.plan", dict(name="D · 五项对照", goal="验证全部五项均产生独立作用", items=all_items)
    )
    manifests = []
    negative = {}
    for stem, w in zip(("A", "B", "C", "All"), s["work"] + [all_five]):
        out = run(
            "work.integrate",
            dict(id=w["id"], revision=w["revision"], signature=w["signature"], verify=True),
        )
        require(out["status"] == "runnable", "独立产物未通过验证")
        folder = target / stem
        shutil.copytree(store.root / out["path"], folder)
        check = works.standalone_check(folder)
        require(
            check["status"] == "runnable" and not list(folder.rglob(".git")), "交付目录验证失败"
        )
        manifests.append(
            {"folder": stem, "commit": out["commit"], "receipt": check, "items": w["plan"]["items"]}
        )
        if stem == "A":
            with tempfile.TemporaryDirectory(dir=store.root / "state") as scratch:
                clone = Path(scratch) / "fault"
                shutil.copytree(folder, clone)
                main = clone / "main.py"
                original = main.read_text()
                main.write_text(original.replace("if skip != 'chroma':", "if False:"))
                probe = subprocess.run(
                    worker.sandbox(clone, ["main.py"], 4), capture_output=True, timeout=6
                )
                refusal = works.standalone_check(clone)
                require(
                    probe.returncode == 0
                    and refusal["status"] == "failed"
                    and "chroma" in refusal["reason"],
                    "假成功未能识别",
                )
                main.write_text(original)
                recovered = works.standalone_check(clone)
                require(recovered["status"] == "runnable", "恢复后仍未通过")
                negative = {
                    "entry_exit": probe.returncode,
                    "refused": refusal,
                    "recovered": recovered,
                }
    report = run("report.save")
    packet = run("handoff", dict(idea=s["idea"][0]["id"]))
    events = []
    last = 0
    while True:
        result = run("trace.search", dict(cursor=last, limit=80))
        events.extend(result["items"])
        if not result["remaining"]:
            break
        last = result["next"]

    def dump(name, content):
        (target / name).write_text(
            json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
        )

    dump("source-selection.json", {"files": files, "inheritance": sources, "child": child["id"]})
    dump("work-receipts.json", manifests)
    refs = run("asset.check", dict(id=asset["id"]))
    require(refs["intact"] and len(refs["used_by"]) >= 2, "资产来源或引用者不完整")
    dump("asset.json", {"asset": asset, "references": refs})
    dump("negative-control.json", negative)
    dump("handoff.json", packet)
    dump("report.json", report["facts"])
    dump("events.json", events)
    (target / "report.md").write_text(markdown(report["facts"]), encoding="utf8")
    with store.tx() as db:
        c = storage.Context(store, db, pid, actor, storage.uid("audit"))
        c.repo.verify_original(p["manifest"])
        for v in c.items("variant"):
            c.repo.inspect(v["id"], v["commit"])
        cps = c.items("checkpoint")
        dump("checkpoints.json", cps)
        checks = sorted({cp["trigger"] for cp in cps})
        require(len(checks) == 5, "五类检查点不全")
    safe = backup.snapshot(store, store.root / "backups/snapshot.zip")
    result = backup.restore(
        store.root / "backups/snapshot.zip",
        store.root / "backups/restored",
        safe["sha256"],
        store.limit // 2,
    )
    dump("restore-check.json", {"snapshot": safe, "result": result})
    for t in done:
        evidence = target / "runs" / t["id"]
        evidence.mkdir(parents=True)
        for f in ("stdout", "stderr"):
            shutil.copyfile(store.root / t["path"] / f, evidence / f)
    dump(
        "files.json",
        {
            p.relative_to(target).as_posix(): digest_file(p)
            for p in target.rglob("*")
            if p.is_file()
        },
    )
    return dict(
        project=pid,
        ideas=len(state()["idea"]),
        tasks=len(done),
        events=len(events),
        reports=1,
        work=[
            dict(name=m["folder"], commit=m["commit"], metrics=m["receipt"]["metrics"])
            for m in manifests
        ],
        checkpoints=checks,
        restore=result["integrity"],
        negative=negative["refused"]["status"],
        demo=True,
    )
