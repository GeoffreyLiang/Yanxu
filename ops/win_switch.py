"""Prepare and bind the native copy without replaying any old model request or approval."""

import argparse
import contextlib
import json
import os
from pathlib import Path
import sqlite3
import uuid

from server.win_host import check_idle
from server.win_t3 import NativeT3, Workbench
from server.win_workspace import home
from server.storage import Store, Context, uid, now
from server.rules import require
from server.safety import secret_rx
from server.meter import account


BASE = Path(__file__).resolve().parents[1]
CONFIG = BASE / "local.json"
if not CONFIG.is_file():
    raise RuntimeError("Run install-windows.ps1 -ForMigration first")
SETTINGS = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
require(
    SETTINGS.get("platform") == "windows" and SETTINGS.get("migration"),
    "需要独立迁移配置",
)
ROOT = Path(SETTINGS["root"])
STAGE = ROOT / ".staging"
CONF = BASE / "outputs/win-native/windows.local.json"


def report(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(path)


def profile():
    return dict(SETTINGS, migration=False)


def info():
    data = json.loads((ROOT / "state/history.json").read_text(encoding="utf8"))
    with contextlib.closing(
        sqlite3.connect((ROOT / "state/hub.db").as_uri() + "?mode=ro", uri=True)
    ) as db:
        require(check_idle(db), "等待作业结束")
        require(
            not db.execute("select 1 from operations where state='pending'").fetchone(),
            "有未完成操作",
        )
        require(
            not db.execute(
                "select 1 from objects where kind='decision' and json_extract(data,'$.status')='pending'"
            ).fetchone(),
            "请保护现有待审",
        )
        print(
            dict(
                db.execute(
                    "select kind,count(*) from objects where kind in ('desktop_slot','binding','wake','task','gpu_job','idea','memory','local_import') group by kind"
                )
            )
        )
    report(CONF, profile())
    print("messages", sum(len(v) for v in data.values()))
    print(
        "preflight",
        json.loads((ROOT / "migration-native.json").read_text(encoding="utf8"))[
            "counts"
        ],
    )


def store():
    st = Store(
        ROOT,
        None,
        (BASE / "migrations/001.sql").read_text(encoding="utf8"),
        reserve=2048 << 20,
    )
    st.autonomous = True
    return st


def bind():
    require(STAGE.is_file() and ROOT == ROOT.resolve(), "日常副本必须处于离线准备状态")
    info()
    st = store()
    history = json.loads((ROOT / "state/history.json").read_text(encoding="utf8"))
    native = NativeT3(ROOT, profile()["model"])
    work = Workbench(native)
    records = []
    with st.tx() as db:
        for (pid,) in db.execute(
            "select id from projects where json_extract(data,'$.fixture')=0"
        ):
            c = Context(st, db, pid, {"role": "system", "actor": "windows"}, "read")
            p = c.project()
            for binding in c.items("binding", active=True):
                old = binding.get("before_native", binding["thread"])
                require(old in history and binding["mode"] == "t3", "主会话资料缺失")
                slot = c.items("desktop_slot", binding=binding["id"])
                require(len(slot) == 1, "会话位置异常")
                job = dict(
                    slot[0],
                    thread=str(uuid.uuid5(uuid.UUID(work.env_id), "yanxu/" + old)),
                    environment=work.env_id,
                )
                records.append((p, binding, old, job))
    native.install()
    mapped = {}
    with work.session() as token:
        for p, b, old, job in records:
            pid = p["id"]
            if pid not in mapped:
                mapped[pid] = work.project(token, p, None)
            t3project = mapped[pid]
            path = home(native, pid, b["idea"])
            path.mkdir(parents=True, exist_ok=True)
            transcript = path / "历史对话.md"
            lines = [
                "# 旧科研会话记录",
                "",
                "这是旧对话的文字归档。仅作参考，以研序的当前任务、审批、版本和数据为准。",
                "",
            ]
            for row in history[old]:
                body = secret_rx.sub("[敏感内容已隐藏]", row["text"])
                lines.extend(
                    [
                        "## "
                        + row["at"]
                        + " · "
                        + ("研究者或事件" if row["role"] == "user" else "科研 Agent"),
                        "",
                        body,
                        "",
                    ]
                )
            content = "\n".join(lines)
            if not transcript.exists():
                with transcript.open("x", encoding="utf8", newline="\n") as f:
                    f.write(content)
            require(
                transcript.read_text(encoding="utf8")
                == content.replace("\r\n", "\n").replace("\r", "\n"),
                "已有不同的归档文件",
            )
            summary = path / "研究接续.md"
            with st.tx() as db:
                c = Context(st, db, pid, {"role": "system", "actor": "windows"}, "read")
                s = [
                    "# " + p["name"] + " · " + job["title"],
                    "",
                    "先用 yanxu_summary 核对身份和最新进度。下列记录仅为迁移时的索引。",
                    "",
                ]
                for i in c.items("idea"):
                    if b["idea"] and i["id"] != b["idea"]:
                        continue
                    s += [
                        "## " + i["name"],
                        "",
                        i["goal"],
                        "",
                        f"当前状态 {i['status']}，已用 {account(c, i['id'])['used']:.5f} GPU 小时。",
                        "",
                    ]
                    for v in c.items("variant", idea=i["id"]):
                        s += ["- " + v["name"] + " · " + v["id"] + " · " + v["commit"]]
                    s += ["", "最近的任务", ""]
                    for t in c.items("task", idea=i["id"])[-5:]:
                        s += ["- " + t["id"] + " · " + t["name"] + " · " + t["status"]]
                if not summary.exists():
                    with summary.open("x", encoding="utf8") as f:
                        f.write(secret_rx.sub("[敏感内容已隐藏]", "\n".join(s)))
            snapshot = work.shell(token)
            key = work.ensure_idle(token, t3project, job, snapshot)
            with st.tx(True) as db:
                c = Context(
                    st, db, pid, {"role": "system", "actor": "windows"}, uid("migrate")
                )
                current = c.get(b["id"], "binding")
                require(
                    current["active"] and current["thread"] in (old, job["thread"]),
                    "原会话关联发生变化",
                )
                if current["thread"] == old:
                    c.update(
                        current,
                        session_key=key,
                        thread=job["thread"],
                        before_native=old,
                        desktop=dict(project=t3project, environment=work.env_id),
                        verified=True,
                    )
                    c.update(
                        c.get(job["id"]),
                        thread=job["thread"],
                        environment=work.env_id,
                        t3_project=t3project,
                    )
                    c.event(
                        "windows.bound",
                        b["id"],
                        idea=b["idea"],
                        messages=len(history[old]),
                    )
            print("bound", pid, job["title"][:10], len(history[old]), flush=True)
        snap = work.shell(token)
        for p, b, old, job in records:
            rows = [
                r
                for r in snap["threads"]
                if r["id"] == job["thread"] and r["projectId"] == mapped[p["id"]]
            ]
            require(
                len(rows) == 1
                and Path(rows[0]["worktreePath"]) == home(native, p["id"], b["idea"])
                and not rows[0]["activeRunId"]
                and not rows[0]["itemCount"],
                "Windows 主会话状态异常",
            )
    report(
        ROOT / "migration-desktop.json",
        dict(
            environment=work.env_id,
            projects=mapped,
            bindings=len(records),
            messages=sum(len(v) for v in history.values()),
            checked=now(),
        ),
    )
    print("created and verified", len(records))


def activate():
    require(
        STAGE.is_file() and not (ROOT / ".yanxu-windows").exists(), "请先核对新工作区"
    )
    cfg = json.loads(CONF.read_text(encoding="utf8"))
    proof = json.loads((ROOT / "migration-desktop.json").read_text(encoding="utf8"))
    target = BASE / "local.json"
    require(
        json.loads(target.read_text(encoding="utf-8-sig")) == SETTINGS
        and cfg == profile(),
        "配置已改变",
    )
    with store().tx() as db:
        require(
            check_idle(db)
            and db.execute(
                "select count(*) from objects where kind='binding' and json_extract(data,'$.before_native') is not null"
            ).fetchone()[0]
            == proof["bindings"],
            "请核实切换状态",
        )
    require(
        (ROOT / "state/t3-workbench/identity.key").is_file(), "未完成 Windows T3 安装"
    )
    STAGE.rename(ROOT / ".yanxu-windows")
    report(target, cfg)
    print("switched")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["info", "bind", "activate"])
    a = parser.parse_args()
    require(os.name == "nt" and ROOT.resolve() == ROOT, "Windows 目标无效")
    dict(info=info, bind=bind, activate=activate)[a.action]()
