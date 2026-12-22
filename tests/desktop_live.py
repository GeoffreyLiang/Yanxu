"""复跑真实 T3 + Codex 的离线对话，所有模型回合仅在独立样例区返回固定标记。"""

import contextlib
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import uuid

from server import host, storage
from server.rules import require
from server.t3_bridge import T3
from server.t3_runtime import FOLDER
from tests.offline_host import BASE, LAB


def available():
    with socket.socket() as s, socket.socket() as other:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        other.bind(("127.0.0.1", port + 1))
        return port


class Trial:
    def __init__(self, root):
        self.root = root
        self.port = available()
        self.t3 = T3(
            root / "state/t3-runtime" / FOLDER / "t3",
            root / "state/t3-workbench/.t3",
            self.port + 1,
        )
        self.headers = {
            "Host": f"localhost:{self.port}",
            "Origin": f"http://localhost:{self.port}",
            "Content-Type": "application/json",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Dest": "empty",
            "X-RH-Local": "1",
        }

    def request(self, path, data=None):
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", self.port, timeout=6)) as c:
            c.request(
                "POST" if data is not None else "GET",
                path,
                json.dumps(data) if data is not None else None,
                self.headers,
            )
            r = c.getresponse()
            require(r.status == 200, "演练 HTTP 请求未通过")
            if r.getheader("Set-Cookie"):
                self.headers["Cookie"] = r.getheader("Set-Cookie").split(";")[0]
            return json.loads(r.read())

    @contextlib.contextmanager
    def service(self):
        child = subprocess.Popen(
            [
                sys.executable,
                "-EsB",
                "-m",
                "tests.offline_host",
                "--desktop",
                "--codex",
                "--lab",
                self.root.name,
                "--port",
                str(self.port),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            cwd=BASE,
        )
        try:
            until = time.monotonic() + 85
            while True:
                require(
                    child.poll() is None and time.monotonic() < until,
                    "隔离服务启动失败",
                )
                try:
                    if host.local_call(self.root, "ping") == "research-hub-v2":
                        break
                except OSError:
                    pass
                time.sleep(0.25)
            cfg = self.t3.home.parent / ".codex/config.toml"
            require(
                "local_fixture" in cfg.read_text() and not (cfg.parent / "auth.json").exists(),
                "只允许离线账户",
            )
            self.request("/api/local-session", {})
            yield
        finally:
            if child.poll() is None:
                try:
                    host.local_call(self.root, "stop")
                    child.wait(24)
                except (OSError, subprocess.TimeoutExpired):
                    child.terminate()
                    child.wait(15)

    def wait(self, count):
        until = time.monotonic() + 40
        while time.monotonic() < until:
            s = self.request("/api/state")
            s = s.get("state", s)
            require(
                not s["task"] and not s["wake"] and not s["decision"],
                "初次关联不应产生任务或授权",
            )
            require(not s["t3"]["desktop"]["error"], "桌面同步失败")
            if len(s["binding"]) == count and all(b["active"] for b in s["binding"]):
                require(len(set(b["thread"] for b in s["binding"])) == count, "线程编号重复")
                require(not any("session_key" in b for b in s["binding"]), "会话凭据外露")
                require(
                    sum(b["role"] == "manager" for b in s["binding"]) == 1,
                    "总管数量有误",
                )
                return s
            time.sleep(0.25)
        raise RuntimeError("未生成预期会话")

    def verify(self, s, after_restart=False):
        names = {i["id"]: i["name"] for i in s["idea"]}
        require(
            set(names.values()) == {"YX04_ALPHA", "YX04_BETA", "YX04_GAMMA"},
            "演练想法不匹配",
        )
        for b in s["binding"]:
            tid = b["thread"]
            row = self.t3.cli("thread", "show", tid)["thread"]
            require(
                row["projectId"] == b["desktop"]["project"]
                and not row["parentThreadId"]
                and row["runtimeMode"] == "approval-required",
                "目标或权限有误",
            )
            require(row["runCount"] == int(after_restart), "启动或重连触发额外模型回合")
            reply = self.t3.cli("thread", "send", tid, "读取当前研序范围。", "--wait", timeout=35)
            expected = {names[b["idea"]]} if b["idea"] else set(names.values())
            received = {x for x in reply["reply"].split() if x.startswith("YX04_")}
            require(
                reply["status"] == "completed" and received == expected,
                "未获得当前科研范围的 MCP 回执",
            )


def main():
    os.umask(0o077)
    require(
        os.getuid() != 0 and (LAB / ".research-tests").is_file() and not LAB.is_symlink(),
        "未找到普通用户的独立测试区",
    )
    require(
        storage.disk_used(Path.home() / "research-hub") + storage.disk_used(LAB) + (900 << 20)
        < (5120 << 20),
        "隔离环境的剩余预算不足",
    )
    with tempfile.TemporaryDirectory(dir=LAB, prefix="v02-desktop-") as tmp:
        root = Path(tmp).resolve()
        require(root.parent == LAB and root.name.startswith("v02-desktop-"), "目录越界")
        trial = Trial(root)
        with trial.service():
            first = trial.wait(3)
            trial.request(
                "/api/command",
                dict(
                    action="idea.propose",
                    project=first["project"]["id"],
                    request_id="idea_" + uuid.uuid4().hex,
                    args=dict(
                        name="YX04_GAMMA",
                        goal="创建后自动开会话",
                        paragraphs=["合成研究问题"],
                    ),
                ),
            )
            s = trial.wait(4)
            trial.verify(s)
            before = {b["thread"] for b in s["binding"]}
        with trial.service():
            s = trial.wait(4)
            require(before == {b["thread"] for b in s["binding"]}, "重启后会话不一致")
            trial.verify(s, True)
            trial.wait(4)
            project = Path(trial.t3.home.parent) / "workspace" / s["project"]["id"]
            require(
                len(trial.t3.cli("thread", "list", "--project", str(project))) == 4,
                "存在未关联的重复线程",
            )
    print(
        json.dumps(
            dict(
                test="desktop-live",
                environment="isolated",
                provider="fixed-local",
                manager=1,
                ideas=3,
                markers_checked=8,
                stable_after_restart=True,
                automatic_turns=0,
                tasks=0,
            )
        )
    )


if __name__ == "__main__":
    main()
