"""在当前 WSL 普通用户的交互终端重新登记研序桌面端。不会开启网络访问。"""

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import time

from .rules import Problem, require
from .storage import secure_hash
from .t3_bridge import T3, Offline
from .t3_desktop import Workbench, environment, PIN_FILE
from .t3_runtime import FOLDER, PIN


def pin_desktop(t3, label, start, sessions):
    """只登记当前配对窗口中本次随机标签匹配的一个 Windows 桌面会话。"""
    matches = [row for row in sessions if (row.get("client") or {}).get("label") == label]
    if not matches:
        return False
    require(len(matches) == 1, "配对返回了多个会话，原登记保持不变")
    record = matches[0]
    client = record["client"]
    issued = dt.datetime.fromisoformat(record["issuedAt"]).timestamp()
    require(
        record["method"] == "dpop-access-token"
        and record["subject"] == "one-time-token"
        and client.get("deviceType") == "desktop"
        and client.get("os") == "Windows"
        and client.get("browser") == "Electron"
        and "orchestration:operate" in record["scopes"]
        and start - 2 <= issued <= start + 185
        and dt.datetime.fromisoformat(record["expiresAt"]).timestamp() > time.time(),
        "收到的客户端与本次桌面配对不符，原登记保持不变",
    )
    pin = dict(
        version=1,
        env=environment(t3),
        labelHash=secure_hash(label),
        sessionHash=secure_hash(record["sessionId"]),
        issuedAt=record["issuedAt"],
        created=start,
    )
    dest = t3.home.parent / PIN_FILE
    require(not dest.is_symlink(), "桌面登记文件不可使用外部链接")
    with tempfile.NamedTemporaryFile(dir=dest.parent, mode="w", delete=False) as f:
        json.dump(pin, f)
    Path(f.name).replace(dest)
    return True


def pair(root, port):
    base = root / "state"
    binary = base / "t3-runtime" / FOLDER / "t3"
    home = base / "t3-workbench/.t3"
    require(
        root.is_relative_to(Path.home())
        and not root.is_relative_to(Path.home() / "research-hub-tests")
        and (base / ".research-hub").is_file()
        and binary.is_file()
        and binary.resolve().is_relative_to(base)
        and home.resolve().is_relative_to(base)
        and (binary.parent / ".yanxu-archive").read_text().strip() == PIN
        and (base / "research.sock").is_socket()
        and 1024 <= port <= 65535,
        "请先启动正式研序服务",
    )
    t3 = T3(binary, home, port)
    info = Workbench(t3).get("/.well-known/t3/environment")
    require(info["environmentId"] == environment(t3), "环境不匹配")
    label = "研序桌面 " + secrets.token_hex(10)
    start = time.time()
    scopes = [
        "orchestration:read",
        "orchestration:operate",
        "filesystem:read",
        "filesystem:write",
        "providers:manage",
        "settings:write",
        "terminal:read",
        "terminal:operate",
        "source-control:write",
        "diagnostics:read",
        "preview:operate",
    ]
    ticket = t3.cli(
        "auth",
        "pairing",
        "create",
        "--ttl",
        "3m",
        "--label",
        label,
        *[arg for scope in scopes for arg in ("--scope", scope)],
    )
    print("在 T3 桌面客户端的设置 → 环境 → 添加环境 → 远程连接中输入")
    print(f"主机  http://127.0.0.1:{port}")
    print("配对码  " + ticket["credential"])
    print("请勿分享此码，3 分钟内有效。登记成功后仅此桌面会话可在电脑端提交原生审批。")
    while time.time() < start + 185:
        if pin_desktop(t3, label, start, t3.cli("auth", "session", "list")):
            print("桌面配对已登记。网页、Android 的独立配对保持不变。")
            return
        time.sleep(2)
    raise Problem("TIMEOUT", "配对超时，原登记保持不变。")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.home() / "research-hub")
    parser.add_argument("--port", type=int, default=18329)
    args = parser.parse_args()
    try:
        require(
            os.getuid() != 0 and sys.stdin.isatty() and sys.stdout.isatty(),
            "请直接在本机交互终端运行，禁止重定向配对码。",
        )
        pair(args.root.expanduser().resolve(), args.port)
    except (Problem, Offline) as exc:
        sys.exit(str(exc))
    except (ValueError, KeyError, TypeError, OSError):
        sys.exit("未能完成配对。请核对服务版本和运行目录。")
