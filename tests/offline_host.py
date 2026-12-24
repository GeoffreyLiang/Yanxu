"""真实 T3 及 CLI + 合成应答。只允许临时测试根，不读取登录信息。"""

import argparse
import json
import os
import shutil
import threading
import uuid
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from server import host, storage
from server.rules import serial, require

BASE = Path(__file__).resolve().parents[1]
_profile = BASE / "local.json"
LAB = (Path(json.loads(_profile.read_text(encoding="utf-8-sig"))["test_root"]).expanduser()
       if _profile.is_file() else Path.home()/"research-hub-tests")
INSTANCE = "acpRegistry_yanxu_test"


class Synthetic(BaseHTTPRequestHandler):
    """向隔离 app-server 发送固定的工具调用事件。不代理，也不保存请求内容。"""

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_error(404)

    def do_POST(self):
        if self.path != "/v1/responses":
            return self.send_error(404)
        n = int(self.headers.get("Content-Length", 0))
        if n <= 0 or n > 2**22:
            return self.send_error(400)
        raw = self.rfile.read(n)
        if self.headers.get("Content-Encoding") == "zstd" and os.name=="nt":
            import zstandard
            raw=zstandard.ZstdDecompressor().decompress(raw,max_output_size=4<<20)
        elif self.headers.get("Content-Encoding") == "zstd":
            import ctypes

            lib = ctypes.CDLL("libzstd.so.1")
            buf = ctypes.create_string_buffer(4 << 20)
            size = lib.ZSTD_decompress(buf, len(buf), raw, len(raw))
            if not 0 <= size <= len(buf):
                return self.send_error(400)
            raw = buf.raw[:size]
        body = json.loads(raw)
        tools = body.get("tools", [])
        names = [t.get("name", "") for t in tools]
        items = body.get("input", [])
        user = max(
            (n for n, x in enumerate(items) if x.get("role") == "user"), default=0
        )
        replies = [obj for obj in items[user:] if obj.get("type", "").endswith("_output")
                   and str(obj.get("call_id", "")).startswith("call_yx_")]
        show = len(replies) == 1 and "show_review_card" in serial(replies)
        tool = "yanxu_review_card" if show else "yanxu_summary"
        wanted = next((n for n in names if n.endswith(tool)), None)
        finished = bool(replies) and not show
        import re

        marker = (
            re.search(r"YX02-wake_[0-9a-f]+", serial(items[user])) if items else None
        )
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        unique = uuid.uuid4().hex
        rid = "resp_" + unique

        def emit(kind, **fields):
            data = serial({"type": "response." + kind, **fields})
            self.wfile.write(("data: " + data + "\n\n").encode())
            self.wfile.flush()

        emit(
            "created",
            response={"id": rid, "object": "response", "status": "in_progress"},
        )
        if not finished and not wanted:
            entry = dict(
                type="custom_tool_call",
                id="ctc_" + unique,
                call_id="call_yx_" + unique,
                name="exec",
                namespace="functions",
                input="text((await tools.mcp__yanxu__" + tool + "({})).structuredContent)",
                status="completed",
            )
        elif wanted and not finished:
            entry = dict(
                type="function_call",
                id="fc_" + unique,
                call_id="call_yx_" + unique,
                name=wanted,
                arguments="{}",
                status="completed",
            )
        else:
            suffix = ""
            if getattr(self.server, "desktop_proof", False):
                # Only report markers that came back from the MCP tool after the user's turn.
                replies = serial(
                    [
                        x
                        for x in items[user + 1 :]
                        if x.get("type", "").endswith("_output")
                    ]
                )
                found = re.findall(r"YX04_(?:ALPHA|BETA|GAMMA)", replies)
                suffix = " 收到 " + " ".join(sorted(set(found)))
            entry = dict(
                type="message",
                id="msg_" + unique,
                role="assistant",
                status="completed",
                content=[
                    {
                        "type": "output_text",
                        "text": "研序 · 本地演练，已读取科研摘要。"
                        + ((" " + marker.group()) if marker else "")
                        + suffix,
                    }
                ],
            )
        emit(
            "output_item.added", item=dict(entry, status="in_progress"), output_index=0
        )
        emit("output_item.done", item=entry, output_index=0)
        emit(
            "completed",
            response={
                "id": rid,
                "object": "response",
                "status": "completed",
                "output": [entry],
                "usage": {"input_tokens": 12, "output_tokens": 12, "total_tokens": 24},
            },
        )


def synthetic_provider(t, codex=None, endpoint=None):
    config = t.home / "userdata" / "settings.json"
    settings = json.loads(config.read_text())
    echo = t.home.parent / "offline-acp"
    shutil.copyfile(BASE / "tests" / "synthetic_acp.py", echo)
    echo.chmod(0o700)
    settings["providerInstances"] = {
        INSTANCE: {
            "driver": "acpRegistry",
            "enabled": True,
            "displayName": "研序 · 离线回声",
            "config": {"source": "local", "commandArgs": [], "commandPath": str(echo)},
        }
    }
    if codex:
        test_home = t.home.parent / ".codex"
        test_home.mkdir(exist_ok=True)
        require(not (test_home / "auth.json").exists(), "测试账户不能使用登录信息")
        (test_home / "config.toml").write_text(f"""
model_provider = "local_fixture"
model = "gpt-5.5"
check_for_update_on_startup = false
[features]
enable_mcp_apps = true
[analytics]
enabled = false
[model_providers.local_fixture]
name = "Yanxu offline fixture"
base_url = "http://127.0.0.1:{endpoint}/v1"
wire_api = "responses"
requires_openai_auth = false
request_max_retries = 0
stream_max_retries = 0
[projects."{t.home.parent}/workspace"]
trust_level = "trusted"
""")
        settings["providerInstances"]["codex"] = {
            "driver": "codex",
            "enabled": True,
            "config": {"binaryPath": str(codex), "homePath": str(test_home)},
        }
        t.env["CODEX_HOME"] = str(test_home)
    config.write_text(serial(settings))
    t.provider = {
        "instance": "codex" if codex else INSTANCE,
        "model": "gpt-5.5" if codex else "echo",
        "echo": True,
        "enabled": lambda p: p["fixture"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lab", default="v02-lab")
    parser.add_argument("--codex", action="store_true")
    parser.add_argument("--desktop", action="store_true")
    parser.add_argument("--port", type=int, default=18441)
    args = parser.parse_args()
    os.umask(0o077)
    root = (LAB / args.lab).resolve()
    require(
        (LAB / ".research-tests").is_file()
        and root.parent == LAB
        and args.lab.startswith("v02-"),
        "测试路径无效",
    )
    host.usable(root, BASE)
    from server.disk_policy import test_headroom
    remaining=test_headroom()
    require(remaining > 128 << 20, "WSL 测试空间不足")
    st = storage.Store(
        root,
        min(remaining + (storage.disk_used(root) if root.exists() else 0), 1200 << 20),
        (BASE / "migrations/001.sql").read_text(),
    )
    (root / "state/.research-hub").write_text("v2\n")
    codex = LAB / "v02-tools" / "codex" if args.codex else None
    if args.desktop:
        require(
            args.codex and args.lab.startswith("v02-desktop-"),
            "桌面测试要求独立离线模型",
        )
        from server.engine import Hub

        hub = Hub(st, BASE)
        who = {"actor": "tester", "role": "human"}
        if not hub.snapshot(who)["projects"]:
            project = hub.command(
                who,
                dict(
                    action="project.create",
                    args=dict(
                        name="研序 · 合成对话测试", goal="验证会话隔离", skip=True
                    ),
                    request_id=storage.uid("seed"),
                ),
            )
            for number, suffix in enumerate(("ALPHA", "BETA")):
                hub.command(
                    who,
                    dict(
                        action="idea.propose",
                        project=project["id"],
                        args=dict(
                            name="YX04_" + suffix,
                            goal="独立研究范围",
                            paragraphs=["合成想法"],
                            draft=number == 1,
                        ),
                        request_id=storage.uid("seed"),
                    ),
                )
    with ThreadingHTTPServer(("127.0.0.1", 0), Synthetic) as endpoint:
        endpoint.desktop_proof = args.desktop
        bg = threading.Thread(target=endpoint.serve_forever, daemon=True)
        bg.start()
        try:
            host.serve(
                st,
                BASE,
                args.port,
                args.port + 1,
                desktop=args.desktop,
                localhost=args.desktop,
                test_provider=lambda t: synthetic_provider(
                    t, codex, endpoint.server_port
                ),
            )
        finally:
            endpoint.shutdown()


if __name__ == "__main__":
    main()
