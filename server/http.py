"""本机 HTTP 层。来源、Host、短期身份与项目授权各自校验。"""

import io
import json
import os
import secrets
import sqlite3
import threading
import time
import zipfile
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import __version__
from .engine import authenticate_agent
from .pairing import Pairing
from .reports import markdown
from .rules import Problem, require, serial
from .safety import contained, digest_file, scrub
from .storage import Context, secure_hash, uid


class LocalHTTP(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, hub, port, public, *, localhost=False):
        self.hub = hub
        self.public = Path(public)
        self.sessions = {}
        self.pair = Pairing()
        self.codes = {}
        self.serial_lock = threading.Lock()
        self.closing = threading.Event()
        super().__init__(("127.0.0.1", port), Handler)
        self.host = "127.0.0.1:" + str(self.server_port)
        self.local_host = f"localhost:{self.server_port}" if localhost else None
        self.origin = "http://" + self.host
        self.cookie_name = f"RHSession_v2_{self.server_port}"

    def ticket(self):
        value = secrets.token_urlsafe(32)
        with self.serial_lock:
            self.codes = {k: v for k, v in self.codes.items() if v > time.time()}
            self.codes[secure_hash(value)] = time.time() + 120
        return value

    def _new_session(self, host):
        current = time.time()
        self.sessions = {k: v for k, v in self.sessions.items() if v["until"] > current}
        key = secrets.token_urlsafe(40)
        self.sessions[secure_hash(key)] = dict(
            actor=uid("local"), role="human", until=current + 12 * 3600, host=host
        )
        return key

    def redeem(self, value):
        with self.serial_lock:
            require(
                isinstance(value, str) and self.codes.pop(secure_hash(value), 0) > time.time(),
                "登录链接无效或已使用，请从启动器重新打开",
                "AUTH_REQUIRED",
            )
            return self._new_session(self.host)

    def local_session(self, key):
        with self.serial_lock:
            user = self.sessions.get(secure_hash(key or ""))
            if user and user["host"] == self.local_host and user["until"] > time.time():
                return None
            return self._new_session(self.local_host)

    def human(self, key, host):
        with self.serial_lock:
            user = self.sessions.get(secure_hash(key or ""))
            require(
                user and user["host"] == host and user["until"] > time.time(),
                "登录已失效，请从启动器重新打开",
                "AUTH_REQUIRED",
            )
            return user


class Handler(BaseHTTPRequestHandler):
    server_version = "ResearchHub"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(18)

    def security(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; connect-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'none'",
        )
        self.send_header("Connection", "close")
        self.close_connection = True

    def reply(
        self, data, status=200, mime="application/json; charset=utf-8", cookie=None, filename=None
    ):
        raw = data if isinstance(data, bytes) else serial(data).encode()
        self.send_response(status)
        self.security()
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(raw)))
        if cookie:
            self.send_header(
                "Set-Cookie",
                self.server.cookie_name
                + "="
                + cookie
                + "; Path=/api; HttpOnly; SameSite=Strict; Max-Age=43200",
            )
        if filename:
            self.send_header("Content-Disposition", 'attachment; filename="' + filename + '"')
        self.end_headers()
        self.wfile.write(raw)

    def _cookie(self):
        jar = SimpleCookie(self.headers.get("Cookie", ""))
        name = self.server.cookie_name
        return jar[name].value if name in jar else ""

    def _auth(self):
        header = self.headers.get("Authorization", "")
        if header:
            require(
                header.startswith("Bearer ") and not self.headers.get("Origin"),
                "只接受授权的本机命令通道",
                "SCOPE_DENIED",
            )
            return authenticate_agent(
                self.server.hub.store, header[7:], self.headers.get("X-Thread", "")
            )
        return self.server.human(self._cookie(), self.headers["Host"])

    def validate(self, post):
        host = self.headers.get("Host")
        require(
            self.client_address[0] == "127.0.0.1"
            and host
            and self.headers.get_all("Host") == [host]
            and host in (self.server.host, self.server.local_host),
            "仅接受本机回环",
            "SCOPE_DENIED",
        )
        origin = self.headers.get("Origin")
        expected = "http://" + host
        require(
            self.headers.get_all("Origin", []) in ([], [expected]), "拒绝其他来源", "SCOPE_DENIED"
        )
        # 允许从收藏夹、桌面或聊天链接进入空白页面。API 仍限定同源。
        landing = (
            not post
            and urlsplit(self.path).path in ("/", "/index.html")
            and self.headers.get("Sec-Fetch-Mode") == "navigate"
            and self.headers.get("Sec-Fetch-Dest") == "document"
        )
        require(
            landing or self.headers.get("Sec-Fetch-Site", "same-origin") in ("none", "same-origin"),
            "拒绝跨站请求",
            "SCOPE_DENIED",
        )
        if post:
            pair_route = (
                urlsplit(self.path).path in ("/api/pair/start", "/api/pair/receive")
                and self.headers.get("X-RH-Pair") == "1"
                and not origin
            )
            require(
                self.headers.get("X-RH-Local") == "1"
                and (pair_route or self.headers.get("Authorization") or origin == expected),
                "需要本机会话及原始来源",
                "SCOPE_DENIED",
            )
            require(
                self.headers.get_content_type() == "application/json"
                and not self.headers.get("Transfer-Encoding"),
                "需要 JSON 请求",
            )
            require(len(self.headers.get_all("Content-Length", [])) == 1, "内容长度无效")
            n = int(self.headers.get("Content-Length", "0"))
            require(0 < n <= 1572864, "请求体超限")

            def bad_number(x):
                raise ValueError("non-finite")

            payload = json.loads(self.rfile.read(n), parse_constant=bad_number)
            require(isinstance(payload, dict), "需要 JSON 对象")
            return payload

    def route(self, post):
        body = self.validate(post)
        url = urlsplit(self.path)
        path = url.path
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        hub = self.server.hub
        if not post and path == "/health":
            return self.reply(
                {
                    "ok": not self.server.closing.is_set(),
                    "product": "research-hub",
                    "protocol": 1,
                    "version": __version__,
                    "platform": "windows" if os.name=="nt" else "linux",
                }
            )
        if not post and path in ("/", "/index.html", "/app.js", "/app.css", "/mark.svg"):
            filename = "index.html" if path == "/" else path[1:]
            mime = {
                ".html": "text/html",
                ".js": "text/javascript",
                ".css": "text/css",
                ".svg": "image/svg+xml",
            }[Path(filename).suffix]
            return self.reply(
                (self.server.public / filename).read_bytes(), mime=mime + "; charset=utf-8"
            )
        if post and path == "/api/local-session":
            require(
                self.headers["Host"] == self.server.local_host
                and self.headers.get_all("Origin") == ["http://" + self.headers["Host"]]
                and self.headers.get_all("Sec-Fetch-Site") == ["same-origin"]
                and self.headers.get("Sec-Fetch-Dest") == "empty"
                and self.headers.get("Sec-Fetch-Mode") in ("cors", "same-origin")
                and "Authorization" not in self.headers
                and not body,
                "只允许从本机 localhost 看板进入",
                "SCOPE_DENIED",
            )
            return self.reply({"ok": True}, cookie=self.server.local_session(self._cookie()))
        if post and path == "/api/login":
            require(
                self.headers["Host"] == self.server.host, "一次性入口地址不匹配", "SCOPE_DENIED"
            )
            return self.reply({"ok": True}, cookie=self.server.redeem(body.get("ticket", "")))
        if post and path in ("/api/pair/start", "/api/pair/receive"):
            require(not hub.require_t3, "请使用 T3 研序插件申请关联", "SCOPE_DENIED")
            require(
                self.headers.get("X-RH-Pair") == "1" and not self.headers.get("Origin"),
                "仅本机命令入口",
                "SCOPE_DENIED",
            )
            if path.endswith("start"):
                return self.reply(
                    self.server.pair.begin(body["thread"], body["proof"], body["action"])
                )
            return self.reply(self.server.pair.status(body["id"], body["secret"]))
        auth = self._auth()
        if post and path == "/api/command":
            out = hub.command(auth, body)
            return self.reply({"ok": True, "data": out})
        require(auth["role"] == "human", "仅研究者可访问", "SCOPE_DENIED")
        if post and path == "/api/t3/presets":
            require(
                self.headers.get_all("Sec-Fetch-Site") == ["same-origin"]
                and self.headers.get("Sec-Fetch-Dest") == "empty"
                and "Authorization" not in self.headers,
                "只允许本机看板管理供应商", "SCOPE_DENIED",
            )
            presets = getattr(hub.t3, "presets", None)
            require(presets, "仅正式环境可管理供应商", "CAPABILITY_MISSING")
            return self.reply(presets.manage(body))
        if not post and path == "/api/reconstruction/image":
            from .reconstruction_files import image_bytes

            with hub.store.tx() as db:
                c = Context(hub.store, db, query["project"], auth, uid("image"))
                data, mime = image_bytes(c, query["id"], int(query["index"]))
            return self.reply(data, mime=mime)
        if post and path == "/api/mobile":
            from .t3_bridge import Offline

            require(hub.phone, "这个工作区没有连接手机", "CAPABILITY_MISSING")
            try:
                return self.reply({"mobile": hub.phone.manage(body)})
            except Offline as exc:
                raise Problem("CAPABILITY_MISSING", str(exc)) from exc
        if post and path == "/api/t3/entry":
            from .t3_bridge import Offline

            require(hub.t3, "未启用 T3，请启动研序正式服务", "CAPABILITY_MISSING")
            try:
                return self.reply({"entry": hub.t3.pair(), "url": hub.t3.url})
            except Offline as exc:
                raise Problem("CAPABILITY_MISSING", "T3 暂时离线，请稍后重试") from exc
        if post and path == "/api/pair/answer":
            require(not hub.require_t3, "请在 T3 网页核对", "SCOPE_DENIED")
            return self.reply(self.server.pair.answer(hub, auth, body))
        if not post and path == "/api/pair/list":
            return self.reply({"pairs": self.server.pair.views()})
        if not post and path == "/api/state":
            return self.reply(
                {**hub.snapshot(auth, query.get("project")), "pairs": self.server.pair.views()}
            )
        if not post and path == "/api/events":
            cursor = int(query.get("after", 0))
            self.send_response(200)
            self.security()
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            self.wfile.write(b": ready\n\n")
            self.wfile.flush()
            for _ in range(25):
                if self.server.closing.is_set() or auth["until"] < time.time():
                    break
                with hub.store.tx() as db:
                    last = db.execute("SELECT coalesce(max(seq),0) FROM events").fetchone()[0]
                if last != cursor:
                    self.wfile.write(
                        ("id: " + str(last) + "\ndata: " + str(last) + "\n\n").encode()
                    )
                    self.wfile.flush()
                    return
                self.server.closing.wait(0.5)
            self.wfile.write(b"event: refresh\ndata: 0\n\n")
            return
        if not post and path == "/api/export":
            pid = query["project"]
            with hub.store.tx() as db:
                c = Context(hub.store, db, pid, auth, "download")
                c.project()
                obj = c.get(query["id"])
                if obj["kind"] == "report":
                    return self.reply(
                        markdown(obj["facts"]).encode(),
                        mime="text/markdown; charset=utf-8",
                        filename=obj["id"] + ".md",
                    )
                if obj["kind"] == "idea":
                    data = hub.handoff(c, {"idea": obj["id"]})
                    return self.reply(
                        json.dumps(data, ensure_ascii=False, indent=2).encode(),
                        filename="handoff-" + obj["id"] + ".json",
                    )
                require(
                    obj["kind"] == "work" and obj["status"] == "runnable",
                    "只有核验通过的工程可下载",
                )
                root = contained(c.repo.root, "works/" + obj["id"])
                require(
                    obj.get("package_hash") == digest_file(contained(root, "work.lock.json")),
                    "交付清单摘要已改变",
                    "INTEGRITY_ERROR",
                )
                require(
                    json.loads(contained(root, "receipt.json").read_text(encoding="utf8"))
                    == obj["receipt"],
                    "交付回执已改变",
                    "INTEGRITY_ERROR",
                )
                lock = json.loads(contained(root, "work.lock.json").read_text(encoding="utf8"))
                require(lock["commit"] == obj["commit"], "清单版本不符")
                files = lock["sha256"]
                data = io.BytesIO()
                with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as z:
                    for name, digest in files.items():
                        src = contained(root, name)
                        require(
                            src.is_file()
                            and src.stat().st_nlink == 1
                            and digest_file(src) == digest,
                            "交付内容已变化，请重新核验",
                            "INTEGRITY_ERROR",
                        )
                        z.write(src, name)
                    for name in ("work.lock.json", "receipt.json"):
                        z.write(contained(root, name), name)
                return self.reply(
                    data.getvalue(), mime="application/zip", filename=obj["id"] + ".zip"
                )
        raise Problem("NOT_FOUND", "请求地址不存在")

    def serve(self, post):
        try:
            self.route(post)
        except (BrokenPipeError, ConnectionResetError):
            return
        except Problem as exc:
            status = {
                "AUTH_REQUIRED": 401,
                "SCOPE_DENIED": 403,
                "NOT_FOUND": 404,
                "CONFLICT": 409,
                "STALE_REVISION": 409,
                "OUTCOME_UNKNOWN": 409,
                "CAPABILITY_MISSING": 422,
            }.get(exc.code, 400)
            self.reply(
                {
                    "ok": False,
                    "error": exc.code,
                    "message": exc.message,
                    "detail": scrub(exc.extra),
                },
                status,
            )
        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            OverflowError,
            AttributeError,
            RecursionError,
        ):
            self.reply(
                {
                    "ok": False,
                    "error": "INVALID",
                    "message": "输入不完整、格式无效或路径越界，请核对后提交",
                },
                400,
            )
        except sqlite3.IntegrityError:
            self.reply(
                {"ok": False, "error": "CONFLICT", "message": "关联、版本或唯一性约束冲突"}, 409
            )
        except (OSError, PermissionError):
            self.reply(
                {
                    "ok": False,
                    "error": "IO_ERROR",
                    "message": "本机文件或外部只读接口不可用，请核对位置与访问权限",
                },
                422,
            )
        except Exception:
            self.reply(
                {
                    "ok": False,
                    "error": "SERVER_ERROR",
                    "message": "未能确认结果，请核对事件与运行现场",
                },
                500,
            )

    def do_GET(self):
        self.serve(False)

    def do_POST(self):
        self.serve(True)
