"""研序 MCP Apps 服务，标准输入输出 JSON-RPC，配对凭据只在进程内部流转。"""

import argparse
import hmac
import json
import os
from pathlib import Path
import secrets
import socket
import sys

URI = "ui://yanxu/research.html"
MIME = "text/html;profile=mcp-app"
KEY = secrets.token_hex(32)
LABEL = "研序 0.0.2"
RESOURCE = {"uri": URI, "name": "研序科研卡片", "mimeType": MIME}
READ = {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}
WRITE = {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False}
TEXT = {"type": "string"}
INT = {"type": "integer", "minimum": 1}
ACTIONS = """先用 yanxu_summary 核对当前范围。项目总管可 project.digest、manager.propose(idea,revision,changes,why)、
idea.propose(name,goal,paragraphs)、question.ask(title,context)。主会话可 handoff、context.get、
idea.request_activation(revision) 为自己的草稿申请激活，等待本人在 T3 批准后才可创建方案，
variant.create(name,revision)、variant.diff(id)、variant.save(id,revision,changes,reason)、
round.list(variant)、round.propose(variant,commit,revision,name,command,dataset,space,seed,timeout,max_count,seconds_budget,retries,device,method,protocol,split,environment,weights,stop_rule)、
experiment.enqueue(round,revision,config)、probe.status、probe.extend(seconds,reason)、probe.estimate、
reconstruction.prepare(model,dataset,split,version可选) 分配本 Idea 的首版重建空目录，续版用 reconstruction.prepare(series,version可选)，
用研究者授权的模型和研序 reconstruct.py 写入指定目录，成功后自动发起验收。分配目录不授权执行实验。
reconstruction.review(id,revision) 仅重提验收。仅本人在 T3 确认可用后才会清理列出的旧评价结果。
受管 CPU 轮次可在 round.propose 指定 evaluation_files 文件名列表，脚本写入 YANXU_OUTPUT_DIR 下这些文件（每个最多 1 MiB）。
memory.add(category,text,sources)、task.status(task)、log.get、question.ask 和 session.mail。
不得代答审批，失败重跑必须重新提案并包含 retry_of。"""


def spec(name, description, properties, required=None, read=False, ui=False):
    row = {
        "name": "yanxu_" + name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": properties,
            "required": required or [],
        },
        "annotations": READ if read else WRITE,
    }
    if ui:
        row["_meta"] = {"ui": {"resourceUri": URI}, "ui/resourceUri": URI}
    return row


TOOLS = [
    spec(
        "summary",
        "查看已绑定的项目或 Idea，显示预算、待审、实验进度及候选清单。",
        {},
        read=True,
        ui=True,
    ),
    spec(
        "attach",
        "向研究者请求关联当前 T3 主会话。需要研序项目 ID、Idea ID（总管省略）及当前 T3 线程 ID。核对码交由本人确认。",
        {
            "project": TEXT,
            "idea": TEXT,
            "role": {"enum": ["manager", "agent"], "type": "string"},
            "thread": TEXT,
        },
        ["project"],
    ),
    spec(
        "research",
        ACTIONS,
        {"action": TEXT, "params": {"type": "object"}, "request_id": TEXT},
        ["action"],
    ),
    spec(
        "choices",
        "基于来源清单提交选中的新候选审批。不会启动实验。",
        {
            "round": TEXT,
            "revision": INT,
            "selected": {"type": "array", "items": INT},
            "configs": {"type": "array", "items": {"type": "object"}},
            "timeout": INT,
            "seconds_budget": INT,
            "request_id": TEXT,
        },
        ["round", "revision", "selected"],
    ),
]


def rpc(endpoint, op, args):
    if op == "attach":
        thread = os.environ.get("T3CODE_THREAD_ID")
        if thread:
            args["thread"] = thread
        if not args.get("thread"):
            return {
                "error": "当前客户端未提供 T3CODE_THREAD_ID。请从 T3 会话链接复制线程 ID，并传入 thread。"
            }
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(25)
        conn.connect(endpoint)
        conn.sendall(
            (json.dumps(dict(op=op, key=KEY, args=args), ensure_ascii=False) + "\n").encode()
        )
        return json.loads(conn.makefile("rb").readline(4 << 20))


def answer(method, p, endpoint):
    if method == "initialize":
        proto = p.get("protocolVersion", "2025-06-18")
        return {
            "protocolVersion": proto
            if proto in ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")
            else "2025-11-25",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "yanxu", "version": "0.0.2", "title": LABEL},
            "instructions": "科研对话开始时先调用 yanxu_summary。项目总管只汇总和提议。Idea 主会话通过 handoff 核对交接与运行任务。审批仅由研究者在已配对的 T3 端完成。",
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "resources/list":
        return {"resources": [RESOURCE]}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read" and p.get("uri") == URI:
        return {
            "contents": [
                {
                    **RESOURCE,
                    "text": Path(__file__).with_name("card.html").read_text(encoding="utf8"),
                    "_meta": {"ui": {"prefersBorder": False}},
                }
            ]
        }
    if method == "tools/call" and p["name"] in {v["name"] for v in TOOLS}:
        try:
            output = rpc(endpoint, p["name"].removeprefix("yanxu_"), p.get("arguments", {}))
        except (ValueError, OSError):
            output = {"error": "研序服务暂未连接，请稍后重试。"}
        contents = output.get("data", output)
        return {
            "content": [{"type": "text", "text": json.dumps(contents, ensure_ascii=False)}],
            "structuredContent": contents,
            "isError": "error" in output,
        }
    raise KeyError(method)


def main():
    global KEY
    parser = argparse.ArgumentParser()
    parser.add_argument("--socket", required=True)
    opt = parser.parse_args()
    # T3 会为支持的提供方注入稳定线程 ID。重启进程后仍能找到同一绑定。
    # 没有线程 ID 时保留进程级凭证，重连后要求用户确认。
    tid = os.environ.get("T3CODE_THREAD_ID")
    secret = Path(opt.socket).parent / "t3-workbench" / "identity.key"
    if tid and secret.is_file():
        KEY = hmac.digest(secret.read_bytes(), tid.encode(), "sha256").hex()
    for line in sys.stdin:
        ident = None
        try:
            msg = json.loads(line)
            if "id" not in msg:
                continue
            ident = msg["id"]
            result = {"result": answer(msg["method"], msg.get("params", {}), opt.socket)}
        except (ValueError, KeyError, TypeError, AttributeError):
            result = {
                "error": {"code": -32602, "message": "Unsupported method or invalid arguments"}
            }
        print(json.dumps({"jsonrpc": "2.0", "id": ident, **result}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
