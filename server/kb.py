"""只经由已注册的 Windows MCP 客户端读取共享模板及笔记片段。"""

import json
import os
import subprocess
from pathlib import PurePosixPath


def invoke(name, **args):
    if name not in ("kb_status", "bm_search", "bm_read"):
        raise PermissionError("仅允许读取引用")
    req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": args},
    }
    python = os.environ.get("YANXU_KB_PYTHON")
    client = os.environ.get("YANXU_KB_CLIENT")
    if not python or not client:
        raise ConnectionError("未设置只读知识库适配器")
    p = subprocess.run(
        [python, "-I", "-B", "-X", "utf8", client],
        input=json.dumps(req).encode() + b"\n",
        timeout=8,
        capture_output=True,
    )
    r = json.loads(p.stdout)
    if "error" in r or r.get("result", {}).get("isError"):
        raise ConnectionError("个人知识库服务拒绝访问")
    data = r["result"]
    return data.get("structuredContent") or json.loads(data["content"][0]["text"])


def status():
    try:
        r = invoke("kb_status")
        if r.get("project") != "main" or r.get("role") != "active" or not r.get("writable"):
            return {"ready": False, "state": "主机冻结或权限受限"}
        return {"ready": True, "state": "已连接 · 仅读取", "project": "main"}
    except Exception:
        return {"ready": False, "state": "离线 · 引用未刷新"}


def check_path(path):
    if (
        not isinstance(path, str)
        or not path
        or "\\" in path
        or ":" in path
        or any(x in ("", ".", "..") for x in path.split("/"))
        or not (
            path.startswith(("01_Global/", "07_System/Templates/"))
            or path in ("01_Global", "07_System/Templates")
        )
    ):
        raise PermissionError("仅允许共享全局资料和系统模板")
    return str(PurePosixPath(path))


def search(query, path="01_Global", page=1):
    if not status()["ready"]:
        raise ConnectionError("引用未刷新")
    results = invoke(
        "bm_search",
        project="main",
        query=query,
        mode="text",
        page=page,
        page_size=6,
        path=check_path(path),
    )
    return [
        {"source": check_path(r["file_path"]), "id": r.get("external_id"), "label": r.get("title")}
        for r in results["results"]
    ]


def excerpt(source, line=1):
    if not status()["ready"]:
        raise ConnectionError("引用未刷新")
    note = invoke(
        "bm_read",
        project="main",
        identifier=check_path(source),
        output_format="json",
        start_line=line,
        end_line=line + 7,
    )
    if check_path(note["file_path"]) != source:
        raise PermissionError("来源不匹配")
    return {
        k: note.get(k)
        for k in (
            "title",
            "permalink",
            "file_path",
            "checksum",
            "content",
            "start_line",
            "end_line",
            "has_more",
            "next_start_line",
        )
    }
