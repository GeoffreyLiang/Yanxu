"""仅使用独立 WSL 库、本机 Windows 样例和真实 T3 网页。无需模型。"""

import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from server import host, storage
from server.rules import require
from tests.desktop_live import Trial
from tests.offline_host import LAB, BASE


def main():
    os.umask(0o077)
    require(
        os.getuid() and (LAB / ".research-tests").is_file() and not LAB.is_symlink(),
        "独立测试区未就绪",
    )
    from server.disk_policy import test_headroom
    require(test_headroom()>(900<<20),
        "预算不足",
    )
    outputs = BASE / "outputs"
    outputs.mkdir(exist_ok=True)
    with contextlib.ExitStack() as cleanup:
        root = Path(
            cleanup.enter_context(tempfile.TemporaryDirectory(dir=LAB, prefix="local-mcp-"))
        )
        src = Path(cleanup.enter_context(tempfile.TemporaryDirectory(dir=outputs, prefix="原件-")))
        (src / "研究 资料.txt").write_text("local-only-synthetic!")
        (src / ".env").write_text("not imported")
        windows = subprocess.check_output(["wslpath", "-w", str(src)], text=True).strip()
        trial = Trial(root)
        trial.port = 18583
        trial.headers.update(Host="localhost:18583", Origin="http://localhost:18583")
        subprocess.run(
            [
                sys.executable,
                "-EsB",
                "research.py",
                "init",
                "--root",
                str(root),
                "--budget-mib",
                "1200",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        work = root / "state/t3-workbench/.codex"
        work.mkdir(parents=True)
        (work / "config.toml").write_text('model = "gpt-5.5"\n')
        proc = subprocess.Popen(
            [
                sys.executable,
                "-EsB",
                "research.py",
                "serve",
                "--desktop",
                "--localhost",
                "--port",
                str(trial.port),
                "--t3-port",
                str(trial.port + 1),
                "--root",
                str(root),
                "--budget-mib",
                "1200",
            ],
            cwd=BASE,
            stdout=subprocess.DEVNULL,
        )

        def stop():
            if proc.poll() is None:
                try:
                    host.local_call(root, "stop")
                    proc.wait(22)
                except (OSError, subprocess.TimeoutExpired):
                    proc.terminate()
                    proc.wait(12)

        cleanup.callback(stop)

        def wait(fn):
            for _ in range(160):
                require(proc.poll() is None, "隔离服务退出")
                if value := fn():
                    return value
                time.sleep(0.4)
            raise RuntimeError("验收超时")

        wait(lambda: (root / "state/control.sock").exists())
        trial.request("/api/local-session", {})

        def command(action, project=None, **args):
            return trial.request(
                "/api/command",
                dict(action=action, project=project, args=args, request_id=storage.uid("qa")),
            )["data"]

        p = command("project.create", name="本地快照验收", goal="只测试导入", skip=True)
        i = command("idea.propose", p["id"], name="快照隔离", goal="只读", paragraphs=["测试资料"])

        def state():
            return trial.request("/api/state")

        tid = wait(
            lambda: next((b["thread"] for b in state()["binding"] if b["idea"] == i["id"]), None)
        )
        mcp = cleanup.enter_context(
            subprocess.Popen(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(BASE / "t3/mcp.py"),
                    "--socket",
                    str(root / "state/research.sock"),
                ],
                env={
                    "LANG": "C.UTF-8",
                    "T3CODE_THREAD_ID": tid,
                    "HOME": str(work.parent),
                    "PATH": "/usr/bin:/bin",
                },
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
            )
        )

        def call(op, **args):
            mcp.stdin.write(
                json.dumps(
                    dict(
                        jsonrpc="2.0",
                        id=1,
                        method="tools/call",
                        params=dict(name="yanxu_local_" + op, arguments=args),
                    )
                )
                + "\n"
            )
            mcp.stdin.flush()
            res = json.loads(mcp.stdout.readline())["result"]
            require(not res["isError"], "MCP 返回错误")
            return res["structuredContent"]

        scan = call("preview", path=windows)
        require(scan["included"] == 1 and scan["excluded"] == 1, "纳入清单异常")
        req = call("import", path=windows, signature=scan["signature"], label="合成验收窗口")
        key = req["import_id"]
        require(req["status"] == "queued" and not req["decision"], "未直接排队")
        wait(lambda: call("read", import_id=key)["status"] == "ready")
        require((src / "研究 资料.txt").read_text() == "local-only-synthetic!", "原文件被修改")
        (src / "研究 资料.txt").write_text("updated outside")
        read = call("read", import_id=key, path="研究 资料.txt")
        require(
            read["content"] == "local-only-synthetic!"
            and not state()["task"]
            and not state()["wake"],
            "未保持快照或启动了实验",
        )
        require(not state()["decision"] and not state()["delivery"], "产生了多余的审批或投递")
        preview = call("preview", path=windows, mode="dataset")
        req = call("import", path=windows, mode="dataset", signature=preview["signature"])
        ref = req["import_id"]
        wait(lambda: call("read", import_id=ref)["status"] == "ready")
        live = call("read", import_id=ref, path="研究 资料.txt")
        require(live.get("input") == "ref:" + ref and live["content"] == "updated outside"
                and not (root / "imports" / ref).exists()
                and state()["local_references"][0]["version"] == live["version"],
                "只读引用或看板版本不一致")
        print(
            "PASS: Windows -> T3 MCP -> snapshot + read-only reference -> MCP read + dashboard; no experiment",
            flush=True,
        )


if __name__ == "__main__":
    main()
