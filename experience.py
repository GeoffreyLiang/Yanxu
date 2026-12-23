"""打开独立的合成演练，不读取个人 T3 配置或连接付费模型。"""

import argparse
import hashlib
import os
import sys
import threading
import time
from pathlib import Path
from http.server import ThreadingHTTPServer

from server import host, storage
from server.rules import Problem, require
from server.t3_bridge import Offline
from tests.offline_host import Synthetic, synthetic_provider

ROOT = Path(__file__).resolve().parent
TOOLS = {
    "codex": "edfc602904a8b44824d8741ee1c38574ba880734157e17181de72aa56deac316",
    "codex-code-mode-host": "f7d8d2508f4c757b712ba736579b95d3249b602245136760cd95770cd21d9fec",
}


def prepare(hub):
    actor = {"role": "human", "actor": "demo_setup"}

    def run(action, args, pid=None):
        return hub.command(
            actor, dict(action=action, args=args, project=pid, request_id=storage.uid("fixture"))
        )

    dashboard = hub.snapshot(actor)
    if not dashboard["projects"]:
        check = run("import.preview", dict(source="@fixture"))
        run(
            "demo.prepare",
            dict(
                name="点云几何与纹理联合优化",
                source="@fixture",
                confirmed=True,
                signature=check["signature"],
            ),
        )
        dashboard = hub.snapshot(actor)
    require(all(p["fixture"] for p in dashboard["projects"]), "演练目录只能使用合成资料")
    if not hub.t3.provider:
        print("此环境缺少可选的本机 CLI，仍可验证网页审批和 CPU 批次。", flush=True)
        return
    t = hub.t3
    ws = t.home.parent / "workspace"
    try:
        t.cli("project", "add", str(ws), "--title", "研序 · 合成演练", as_json=False)
    except Offline:
        pass
    records = t.cli("thread", "list", "--project", str(ws))
    pid = dashboard["project"]["id"]
    i = dashboard["idea"][0]
    active = [b for b in dashboard["binding"] if b["active"] and b.get("idea") == i["id"]]
    # 首次创建。后续启动只续用之前的 ID，不能按会话标题猜测。
    ref = t.home.parent / "demo-thread.txt"
    if not ref.exists() and not records and not active:
        opened = t.cli(
            "thread",
            "start",
            str(ws),
            "研序演练 · 请展示科研卡片。",
            "--provider",
            "codex",
            "--model",
            t.provider["model"],
            "--title",
            "曲率优化 · 主会话",
            "--wait",
            timeout=35,
        )
        require(opened.get("status") == "completed", "离线卡片初始化未通过")
        ref.write_text(opened["threadId"])
    if ref.exists() and not active and not any(d["type"] == "link" for d in dashboard["decision"]):
        run(
            "review.request",
            dict(kind="link", params=dict(idea=i["id"], thread=ref.read_text())),
            pid,
        )


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["serve", "stop", "open"])
    parser.add_argument("--test-root", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--budget-mib", required=True)
    parser.add_argument("--reserve-mib", type=int,default=2048)
    parser.add_argument("--port", type=int, default=18337)
    parser.add_argument("--lab", default="v02-demo")
    args = parser.parse_args()
    lab = args.test_root.expanduser().resolve()
    live = args.root.expanduser().resolve()
    root = (lab / args.lab).resolve()
    require(
        root.parent == lab
        and root.name.startswith("v02-")
        and root.is_relative_to(Path.home())
        and lab.is_relative_to(Path.home())
        and lab != Path.home()
        and not lab.is_relative_to(live)
        and not live.is_relative_to(lab)
        and os.getuid() != 0,
        "演练必须使用已确认的普通用户测试区",
    )
    require(
        not lab.exists() or not any(lab.iterdir()) or (lab / ".research-tests").is_file(),
        "演练目录未确认",
    )
    lab.mkdir(mode=0o700, parents=True, exist_ok=True)
    (lab / ".research-tests").touch(exist_ok=True)
    host.usable(root, ROOT)
    try:
        running = host.local_call(root, "ping") == "research-hub-v2"
    except OSError:
        running = False
    if args.action == "stop":
        if running:
            host.local_call(root, "stop")
            for _ in range(240):
                try:
                    with host.leadership(root):
                        print("独立演练已停止。")
                        return
                except Problem:
                    time.sleep(0.1)
            raise Problem("OUTCOME_UNKNOWN", "请核实演练进程")
        print("独立演练未运行。")
        return
    if running:
        print("OPEN " + host.local_call(root, "open"), flush=True)
        return
    require(args.action == "serve", "请先启动演练")
    from server.disk_policy import parse_limit,headroom
    available=headroom(live,lab,parse_limit(args.budget_mib),args.reserve_mib<<20)
    require(available > (100 << 20), "合计预算不足")
    st = storage.Store(
        root,
        min(1280 << 20, available + storage.disk_used(root)),
        (ROOT / "migrations/001.sql").read_text(),
    )
    (root / "state/.research-hub").write_text("v2\n")
    tools = lab / "v02-tools"

    def verify(name, checksum):
        f = tools / name
        if not f.is_file() or f.is_symlink():
            return False
        with f.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest() == checksum

    fixture = all(verify(k, v) for k, v in TOOLS.items())
    with ThreadingHTTPServer(("127.0.0.1", 0), Synthetic) as endpoint:
        bg = threading.Thread(target=endpoint.serve_forever, daemon=True)
        bg.start()
        try:
            host.serve(
                st,
                ROOT,
                args.port,
                args.port + 1,
                on_ready=prepare,
                test_provider=(
                    lambda t: synthetic_provider(t, tools / "codex", endpoint.server_port)
                )
                if fixture
                else None,
            )
        finally:
            endpoint.shutdown()


if __name__ == "__main__":
    try:
        main()
    except (Problem, Offline, OSError) as exc:
        print("演练启动受限 · " + str(exc), file=sys.stderr)
        sys.exit(2)
