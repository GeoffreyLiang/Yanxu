"""Windows 隔离端到端测试，使用真实 T3，可选交互端。"""

import hashlib
from pathlib import Path
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "ops"))
from phone_host import Host, read  # noqa: E402


def verify_center(host):
    """仅限独立的 Windows 测试实例，回读专用 Agent 消息和两条工作流。"""
    assert host.test and not host.ids.with_name("summary.json").is_symlink()
    links = []
    runs = []
    thread = None
    for title in ("合成项目甲", "合成项目乙"):
        result = host.operate("start", dict(
            key=hashlib.sha256((host.test + title).encode()).hexdigest(),
            title=title, question=title + " · 合成待审",
            choices=[dict(value="确认", description="仅测试", requireReason=False)],
        ))
        rid = result["run"]["runId"]
        runs.append((rid, title))
        links.append(f"[{title}](/workflows?env={host.env_id()}&run={rid})")
        mark = "YX-" + hashlib.sha256(str(links).encode()).hexdigest()[:10]
        doc = dict(at=time.time(), pending="\n".join(links), progress=mark, mark=mark)
        assert host.start_or_update(doc, True)["delivered"]
        ids = read(host.ids)
        assert thread is None or ids["thread"] == thread
        thread = ids["thread"]
        info = host.center_info(ids)
        reply = info["messages"][-1]
        assert reply["role"] == "assistant" and all(x in reply["text"] for x in links)
        assert host.start_or_update(doc, True)["dedup"]
        assert len(host.center_info(ids)["messages"]) == len(info["messages"])
    for rid, title in runs:
        detail = host.operate("show", {"run": rid})
        assert detail["run"]["status"] == "waiting" and title in detail["run"]["title"]
        host.operate("cancel", {"run": rid})
    print("PASS: 2 projects, 1 Windows ACP thread, 2 distinct workflow links, no duplicates")


def run(name, verify=False):
    host = Host(name)
    if verify and host.base.exists():
        raise RuntimeError("请指定全新隔离目录")
    installed = host.install()
    print(installed, flush=True)
    proc = subprocess.Popen(
        host.command("serve", "--port", "18478", "--host", "127.0.0.1", "--no-browser"),
        env=host.env,
        cwd=host.workspace,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        for t in range(60):
            if proc.poll() is not None:
                raise RuntimeError("服务启动失败")
            if (host.home / "userdata/server-runtime.json").exists():
                try:
                    host.cli("workflow", "questions")
                    break
                except RuntimeError:
                    pass
            time.sleep(0.35)
        print("ready", host.project()["project"][:6], flush=True)
        if verify:
            return verify_center(host)
        for _ in range(1500):
            if (host.base / "stop").exists():
                break
            time.sleep(0.5)
    finally:
        proc.terminate()
        proc.wait(10)


if __name__ == "__main__":
    run(sys.argv[1], "--verify" in sys.argv[2:])
