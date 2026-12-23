"""仅管理研序 Linux T3 的 Codex 连接。凭据不进入研序命令、数据库和网页响应。"""

import contextlib
import json
import os
import re
import secrets
import sqlite3
import tempfile
import threading
import tomllib
from urllib.parse import urlsplit

from .rules import Problem, require, serial


def private_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        try:
            fp.write(data)
            fp.flush()
            os.fsync(fp.fileno())
            fp.close()
            os.replace(fp.name, path)
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(fp.name)


def endpoint(value):
    require(isinstance(value, str) and 0 < len(value) <= 1024, "请填写 Base URL")
    require(
        all(32 < ord(c) < 127 for c in value) and not re.search(r"[\\?#@]", value),
        "请不要在地址中填写密钥、查询参数或账号",
    )
    url = urlsplit(value)
    require(
        url.hostname and url.port != 0 and url.scheme in ("https", "http"),
        "接口地址无效",
    )
    require(
        url.scheme == "https" or url.hostname in ("localhost", "127.0.0.1", "::1"),
        "远程接口请使用 HTTPS，HTTP 仅限本机",
    )
    require(
        not url.path.rstrip("/").endswith(("/responses", "/chat/completions")),
        "请填写基础地址，例如 https://api.openai.com/v1，省略具体请求路径",
    )
    return value.rstrip("/")


def fields(data, previous=None):
    label = data["name"].strip()
    model = data["model"].strip()
    url = endpoint(data["url"].strip())
    require(
        0 < len(label) <= 60 and label.isprintable(), "请填写 1 至 60 个字符的预设名"
    )
    require(re.fullmatch(r"[a-zA-Z0-9_.:/-]{1,150}", model), "请填写有效的模型 ID")
    same = previous and previous["url"] == url
    key = data.get("key", "").strip() or (previous["key"] if same else "")
    require(
        re.fullmatch(r"[!-~]{1,8192}", key), "请填写 API Key，修改地址时必须重新填写"
    )
    return dict(
        name=label,
        model=model,
        url=url,
        key=key,
        headers=previous.get("headers", {}) if same else {},
    )


def read_current(text):
    cfg = tomllib.loads(text)
    v = cfg.get("model_providers", {}).get("custom", {})
    if not v and cfg.get("model_provider", "openai") == "openai":
        return None
    require(
        cfg.get("model_provider") == "custom"
        and v.get("wire_api", "responses") == "responses"
        and v.get("requires_openai_auth") is False
        and v.get("experimental_bearer_token")
        and set(v)
        <= {
            "name",
            "base_url",
            "wire_api",
            "requires_openai_auth",
            "experimental_bearer_token",
            "http_headers",
        },
        "当前 Codex 使用其他认证或扩展配置，已保留原文件，请先核对",
    )
    return dict(
        name=v["name"],
        model=cfg["model"],
        url=endpoint(v["base_url"]),
        key=v["experimental_bearer_token"],
        headers=v.get("http_headers", {}),
    )


def render(text, row):
    # 只改默认模型与 custom 段。回读对比所有字段，无法安全合并时拒绝写入。
    original = tomllib.loads(text)
    original.update(model=row["model"], model_provider="custom")
    target = dict(
        name=row["name"],
        base_url=row["url"],
        wire_api="responses",
        requires_openai_auth=False,
        experimental_bearer_token=row["key"],
    )
    if row["headers"]:
        target["http_headers"] = row["headers"]
    original.setdefault("model_providers", {})["custom"] = target
    lines = [f"model = {serial(row['model'])}", 'model_provider = "custom"']
    section = ""
    for line in text.splitlines():
        if re.match(r"^\s*\[", line):
            section = line.strip().split("#", 1)[0].strip()
        if section in (
            "[model_providers.custom]",
            "[model_providers.custom.http_headers]",
        ):
            continue
        if not section and re.match(r"^\s*(model_provider|model)\s*=", line):
            continue
        lines.append(line)
    while lines and not lines[-1].strip():
        lines.pop()
    lines += ["", "[model_providers.custom]"]
    for k, val in target.items():
        if k == "http_headers":
            lines.append("[model_providers.custom.http_headers]")
            lines.extend(f"{serial(n)} = {serial(v)}" for n, v in val.items())
        else:
            lines.append(f"{k} = {serial(val)}")
    result = "\n".join(lines) + "\n"
    require(tomllib.loads(result) == original, "无法保留全部 Codex 配置，未切换")
    return result.encode()


def ensure_idle(t3):
    path = t3.home / "userdata/statev2.sqlite"
    try:
        with contextlib.closing(
            sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)
        ) as db:
            busy = db.execute(
                "SELECT 1 FROM orchestration_v2_projection_runs WHERE completed_at IS NULL "
                "UNION ALL SELECT 1 FROM orchestration_v2_projection_runtime_requests "
                "WHERE resolved_at IS NULL AND status='pending' LIMIT 1"
            ).fetchone()
    except sqlite3.Error as exc:
        raise Problem("CONFLICT", "无法确认 T3 是否空闲，请稍后切换") from exc
    require(not busy, "T3 有进行中的回合或待答请求，请结束后再切换", "CONFLICT")


class Presets:
    def __init__(self, t3):
        self.t3 = t3
        self.lock = threading.Lock()
        self.root = t3.home.parent
        self.config = self.root / ".codex/config.toml"
        self.catalog = self.root / "provider-presets.json"

    def load(self):
        for p in (self.catalog, self.config):
            require(p.resolve() == p and not p.is_symlink(), "供应商配置路径异常")
        settings = self.t3.home / "userdata/settings.json"
        if settings.exists():
            cfg = (
                json.loads(settings.read_text())
                .get("providerInstances", {})
                .get("codex", {})
                .get("config", {})
            )
            require(
                not cfg.get("homePath") or cfg["homePath"] == str(self.config.parent),
                "T3 的 Codex 主目录已改变，请先核对",
            )
        text = self.config.read_text() if self.config.exists() else ""
        current = read_current(text)
        rows = json.loads(self.catalog.read_text()) if self.catalog.exists() else {}
        active = next((k for k, v in rows.items() if v == current), None)
        if current and not active:
            active = "imported"
            while active in rows:
                active += "_"
            rows[active] = current
        # 修订号只包含本机文件元数据。
        rev = "-".join(
            str(p.stat().st_mtime_ns) if p.exists() else "0"
            for p in (self.config, self.catalog)
        )
        return text, rows, active, rev

    def view(self):
        _, rows, active, rev = self.load()
        return dict(
            active=active,
            revision=rev,
            items=[
                dict(
                    id=k,
                    name=v["name"],
                    url=v["url"],
                    model=v["model"],
                    hasHeaders=bool(v["headers"]),
                )
                for k, v in rows.items()
            ],
        )

    def manage(self, body):
        with self.lock:
            action = body.get("action")
            if action == "list":
                return self.view()
            require(action in ("save", "use", "delete"), "无效操作")
            text, rows, active, rev = self.load()
            require(
                body.get("revision") == rev,
                "预设已变动，请重新打开后核对",
                "STALE_REVISION",
            )
            key = body.get("id")
            require(key in rows or (not key and action == "save"), "找不到预设")
            if action == "delete":
                require(key != active, "请先切换到其他预设")
                del rows[key]
            if action == "save":
                key = key or secrets.token_hex(12)
                entry = fields(body, rows.get(key))
                require(
                    not any(
                        v["name"].casefold() == entry["name"].casefold()
                        for k, v in rows.items()
                        if k != key
                    ),
                    "已有同名预设，请更换名称",
                )
                rows[key] = entry
            apply = action == "use" or (
                action == "save" and (key == active or body.get("activate") is True)
            )
            before = self.catalog.read_bytes() if self.catalog.exists() else None
            if apply:
                updated = render(text, rows[key])
                ensure_idle(self.t3)
                self.config.parent.mkdir(mode=0o700, exist_ok=True)
            require(self.load()[3] == rev, "配置已变动，请重新打开", "STALE_REVISION")
            private_write(self.catalog, json.dumps(rows, ensure_ascii=False).encode())
            if apply:
                try:
                    private_write(self.config, updated)
                    self.t3.reload_provider()
                except Exception as exc:
                    if text:
                        private_write(self.config, text.encode())
                    else:
                        self.config.unlink(missing_ok=True)
                    if before is None:
                        self.catalog.unlink(missing_ok=True)
                    else:
                        private_write(self.catalog, before)
                    with contextlib.suppress(Exception):
                        self.t3.reload_provider()
                    raise Problem(
                        "CONFLICT", "T3 未能完成切换，原配置已恢复，请检查连接"
                    ) from exc
            return self.view()
