#!/usr/bin/python3 -B
"""隔离 T3 验收用 ACP 协议回声器。只返回固定标记，不读用户资料，不调用模型。"""

import json
import sys
import uuid


def send(**data):
    print(json.dumps({"jsonrpc": "2.0", **data}, ensure_ascii=False), flush=True)


def handle(method, params):
    if method == "initialize":
        return {
            "protocolVersion": 1,
            "agentCapabilities": {"loadSession": True, "promptCapabilities": {}},
            "agentInfo": {"name": "yanxu-offline", "version": "0.0.2"},
            "authMethods": [],
        }
    if method in ("session/new", "session/load", "session/resume"):
        result = {
            "models": {
                "currentModelId": "echo",
                "availableModels": [{"modelId": "echo", "name": "Echo"}],
            }
        }
        if method == "session/new":
            result["sessionId"] = str(uuid.uuid4())
        return result
    if method == "session/prompt":
        text = " ".join(v["text"] for v in params["prompt"] if v["type"] == "text")
        marker = next((s for s in text.split() if s.startswith("YX02-")), "SYNTHETIC")
        send(
            method="session/update",
            params={
                "sessionId": params["sessionId"],
                "update": {
                    "sessionUpdate": "agent_message_chunk",
                    "content": {"type": "text", "text": "研序离线回声 · " + marker},
                },
            },
        )
        return {"stopReason": "end_turn"}
    if method == "session/list":
        return {"sessions": []}
    return {}


if __name__ == "__main__":
    if "--version" in sys.argv:
        print("0.0.2")
        sys.exit(0)
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" in msg and "method" in msg:
            send(id=msg["id"], result=handle(msg["method"], msg.get("params", {})))
