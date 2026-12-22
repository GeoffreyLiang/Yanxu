"""手动会话桥。只与本机通信，连接口令仅存在当前进程。"""

import argparse
import getpass
import hashlib
import http.client
import json
import os
import secrets
import sys
import time
import uuid


def call(port, path, payload, token=None, thread=None):
    headers = {"Content-Type": "application/json", "X-RH-Local": "1"}
    if token:
        headers.update({"Authorization": "Bearer " + token, "X-Thread": thread})
    else:
        headers["X-RH-Pair"] = "1"
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=35)
    try:
        connection.request("POST", path, json.dumps(payload, ensure_ascii=False).encode(), headers)
        response = connection.getresponse()
        data = json.loads(response.read())
        if response.status != 200:
            raise RuntimeError(data.get("error", "error") + " " + data.get("message", ""))
        return data
    finally:
        connection.close()


def connect(port, thread, action):
    verifier = secrets.token_urlsafe(40)
    data = call(
        port,
        "/api/pair/start",
        dict(proof=hashlib.sha256(verifier.encode()).hexdigest(), thread=thread, action=action),
    )
    print(
        "请在研序的“连接申请”核对短码 " + data["code"] + " 并选择允许的操作。3 分钟内有效。",
        file=sys.stderr,
        flush=True,
    )
    while time.time() < data["expires"]:
        time.sleep(1)
        result = call(port, "/api/pair/receive", {"id": data["id"], "secret": verifier})
        if result["state"] == "denied":
            raise RuntimeError("研究者已拒绝连接")
        if result["state"] == "allowed":
            return result
    raise RuntimeError("连接申请超时")


def main():
    parser = argparse.ArgumentParser(
        description="在当前桌面会话中主动交接，禁止提交凭据或他人聊天记录。"
    )
    parser.add_argument("action", nargs="?", default="session")
    parser.add_argument("--port", type=int, default=18327)
    parser.add_argument("--project")
    parser.add_argument("--token-prompt", action="store_true")
    parser.add_argument("--request-id")
    parser.add_argument("--show-thread", action="store_true")
    a = parser.parse_args()
    thread = os.environ.get("CODEX_THREAD_ID") or os.environ.get("CODEX_SESSION_ID")
    if not thread:
        raise RuntimeError(
            "未检测到当前会话环境。请从获准的 Codex 会话运行，或在本机界面使用手动交接。"
        )
    if a.show_thread:
        print(thread)
        return
    single = a.action != "session"
    args = json.loads(sys.stdin.read().strip() or "{}") if single else None
    if a.token_prompt:
        if not a.project:
            raise RuntimeError("手动令牌模式请指定 --project")
        token = getpass.getpass("本次访问凭据：")
        pairing = {"project": a.project}
    else:
        pairing = connect(a.port, thread, a.action)
        token = pairing.pop("access_once")

    def send(action, params, rid=None):
        if action in (
            "context.get",
            "question.ask",
            "inherited",
            "session.mail",
            "session.post",
            "handoff",
        ) and pairing.get("idea"):
            params.setdefault("idea", pairing["idea"])
        if action in ("variant.diff", "variant.save", "variant.promote") and pairing.get("variant"):
            params.setdefault("id", pairing["variant"])
        if action in ("context.get", "round.list", "round.propose") and pairing.get("variant"):
            params.setdefault("variant", pairing["variant"])
        request = {
            "action": action,
            "args": params,
            "project": pairing["project"],
            "request_id": rid or uuid.uuid4().hex,
        }
        answer = call(a.port, "/api/command", request, token, thread)
        print(json.dumps(answer["data"], ensure_ascii=False), flush=True)

    if single:
        send(a.action, args, a.request_id)
    else:
        print(json.dumps({"connected": True, **pairing}, ensure_ascii=False), flush=True)
        for row in sys.stdin:
            if row.strip() in ("exit", "quit"):
                break
            try:
                item = json.loads(row)
                send(item["action"], item.get("args", {}), item.get("request_id"))
            except (ValueError, RuntimeError, KeyError) as e:
                print(json.dumps({"error": str(e)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
        sys.stdin.reconfigure(encoding="utf-8-sig")
    try:
        main()
    except (ValueError, RuntimeError, OSError, KeyError) as e:
        print("无法交接：" + str(e), file=sys.stderr)
        sys.exit(1)
