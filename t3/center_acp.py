"""T3 专用的本地科研中心。只显示由研序生成的摘要，不处理授权、命令或模型请求。"""

import json
import os
import sys
import time
import uuid
from pathlib import Path


def output(**fields):
    print(json.dumps({"jsonrpc": "2.0", **fields}, ensure_ascii=False), flush=True)


def summary(path, prompt):
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc.get("disabled"):
            return "手机审批已撤销。请在电脑研序看板核对设备授权。"
        if time.time() - doc["at"] > 120:
            return "电脑上的研序服务未更新。请先启动正式版研序，再发送“刷新”。"
        if prompt.strip() in ("进度", "实验", "结果", "progress"):
            return doc["progress"]
        if prompt.strip() in ("待审", "审批", "pending"):
            return doc["pending"]
        return doc["pending"] + "\n\n" + doc["progress"]
    except (OSError, ValueError, KeyError, TypeError):
        return "科研中心暂未同步。请在电脑端检查研序服务。"


def handle(method, params, path):
    if method == "initialize":
        return {
            "protocolVersion": 1,
            "agentCapabilities": {"loadSession": True, "promptCapabilities": {}},
            "agentInfo": {"name": "yanxu-center", "version": "0.0.2"},
            "authMethods": [],
        }
    if method in ("session/new", "session/load", "session/resume"):
        if Path(params.get("cwd", os.getcwd())).resolve() != (path.parent / "workspace").resolve():
            raise ValueError("仅支持研序专用项目")
        result = {
            "models": {
                "currentModelId": "overview",
                "availableModels": [{"modelId": "overview", "name": "科研中心 · 本地"}],
            }
        }
        if method == "session/new":
            result["sessionId"] = str(uuid.uuid4())
        return result
    if method == "session/prompt":
        ids = json.loads((path.parent / "mobile-ids.json").read_text(encoding="utf-8"))
        tid = os.environ.get("T3CODE_THREAD_ID")
        if ids.get("thread") and tid and tid != ids["thread"]:
            raise ValueError("不是已登记的科研中心会话")
        text = " ".join(
            item.get("text", "") for item in params.get("prompt", []) if item.get("type") == "text"
        )
        output(
            method="session/update",
            params={
                "sessionId": params["sessionId"],
                "update": {
                    "sessionUpdate": "agent_message_chunk",
                    "content": {"type": "text", "text": summary(path, text)},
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
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    path = Path(sys.argv[1])
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" in msg and "method" in msg:
            try:
                output(id=msg["id"], result=handle(msg["method"], msg.get("params", {}), path))
            except (OSError, ValueError, TypeError, KeyError):
                output(
                    id=msg["id"], error={"code": -32602, "message": "请打开已登记的研序专用会话"}
                )
