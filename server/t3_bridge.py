"""通过 T3 CLI 投递与核对审批，网页和桌面共用科研环境。"""

import datetime as dt
import json
import hmac
import os
import secrets
import subprocess
import threading
import time
from pathlib import Path

from .reviews import delivery
from .rules import Problem, fingerprint, require, serial
from .storage import now, secure_hash
from .t3_review import make_payload, parse_answer


class Offline(Exception):
    pass


class T3:
    workflow = "yanxu-review"
    channel = "t3-browser"

    def __init__(self, binary, home, port):
        self.binary = str(binary)
        self.home = Path(home)
        self.port = port
        self.url = "http://127.0.0.1:" + str(port) + "/workflows"
        self.env = {
            "HOME": str(self.home.parent),
            "T3CODE_HOME": str(self.home),
            "PATH": str(Path(self.binary).parent) + ":/usr/local/bin:/usr/bin:/bin",
            "LANG": "C.UTF-8",
            "USER": os.environ.get("USER", ""),
            "DO_NOT_TRACK": "1",
            "TMPDIR": str(self.home.parent / "tmp"),
        }
        self.lock = threading.Lock()
        self.pins = self.home.parent / "approved-browsers.json"
        self.trusted = json.loads(self.pins.read_text()) if self.pins.exists() else {}
        self.live = False
        self.info = "正在连接 T3"
        self.provider = None
        self.desktop = None

    def status(self):
        return {
            "online": self.live,
            "reason": self.info,
            "mode": "official-web",
            "presets": hasattr(self, "presets"),
            "wake": bool(self.provider),
            "provider": "隔离测试" if self.provider else "按主会话授权 · 无人值守关闭",
        }

    def thread_key(self, thread):
        proof = (self.home.parent / "identity.key").read_bytes()
        return secure_hash(hmac.digest(proof, thread.encode(), "sha256").hex())

    def cli(self, *args, data=None, timeout=12, as_json=True):
        try:
            proc = subprocess.run(
                [self.binary, *args, *(["--json"] if as_json else [])],
                cwd=self.home.parent,
                env=self.env,
                timeout=timeout,
                input=data,
                capture_output=True,
                text=True,
                encoding="utf8",
            )
            if proc.returncode:
                raise Offline("T3 未完成请求，请检查服务和 Workflows 状态")
            return json.loads(proc.stdout) if as_json else proc.stdout.strip()
        except (OSError, subprocess.SubprocessError, ValueError) as ex:
            raise Offline("T3 服务未就绪") from ex

    def _save(self):
        tmp = self.pins.with_suffix(".tmp")
        with tmp.open("w") as f:
            if os.name!="nt":
                os.fchmod(f.fileno(), 0o600)
            json.dump(self.trusted, f)
        tmp.replace(self.pins)

    def pair(self):
        # 只发给研究者的受信入口。密钥只经浏览器 fragment 交给 T3。
        label = "研序 Web " + secrets.token_hex(8)
        data = self.cli("auth", "pairing", "create", "--ttl", "3m", "--label", label)
        with self.lock:
            self.trusted = {
                k: v
                for k, v in self.trusted.items()
                if v["until"] + (0 if v["session"] else 30 * 86400) > time.time()
            }
            self.trusted[secure_hash(label)] = {"until": time.time() + 190, "session": None}
            self._save()
        return self.url + "#token=" + data["credential"]

    def verify_browser(self, session, sessions):
        record = next((r for r in sessions if r.get("sessionId") == session), None)
        if self.desktop and record and record.get("method") == "dpop-access-token":
            from .t3_desktop import desktop_actor

            actor = desktop_actor(self, record)
            require(actor, "只接受已登记的研序桌面客户端", "SCOPE_DENIED")
            return actor
        require(
            record
            and session
            and record.get("method") == "browser-session-cookie"
            and "orchestration:operate" in record.get("scopes", [])
            and dt.datetime.fromisoformat(record["expiresAt"]).timestamp() > time.time(),
            "需要有效的 T3 网页会话，拒绝命令行或代理代答",
            "SCOPE_DENIED",
        )
        key = secure_hash(record.get("client", {}).get("label", ""))
        sid = secure_hash(session)
        with self.lock:
            entry = self.trusted.get(key)
            require(entry, "请从研序的 T3 入口配对浏览器", "SCOPE_DENIED")
            if not entry["session"]:
                issued = dt.datetime.fromisoformat(record["issuedAt"]).timestamp()
                require(
                    entry["until"] - 200 <= issued <= entry["until"],
                    "该配对窗口已关闭",
                    "SCOPE_DENIED",
                )
                entry.update(
                    session=sid, until=dt.datetime.fromisoformat(record["expiresAt"]).timestamp()
                )
                self._save()
            require(
                entry["session"] == sid and entry["until"] > time.time(),
                "浏览器授权不匹配",
                "SCOPE_DENIED",
            )
        return "t3web_" + sid[:20]

    def start(self, payload):
        data = self.cli(
            "workflow", "start", self.workflow, "--input", serial(payload), "--key", payload["key"]
        )
        require(data["run"]["workflow"] == self.workflow, "工作流异常")
        return data["run"]["runId"]

    def receive(self, row, d, payload, detail, sessions):
        run = detail["run"]
        require(
            run["runId"] == row["run"]
            and run["workflow"] == self.workflow
            and run["version"] == 1
            and run["status"] == "completed"
            and run["result"].get("key") == payload["key"]
            and d["revision"] == row["revision_at_open"]
            and d["signature"] == row["signature"],
            "原始审批与回执不一致",
            "STALE_REVISION",
        )
        steps = [s for s in detail["steps"] if s["kind"] == "ask" and s["name"] == "review"]
        require(
            len(steps) == 1
            and steps[0]["status"] == "completed"
            and steps[0]["result"]
            and steps[0]["result"] == run["result"].get("answer"),
            "没有有效的人工选择",
            "SCOPE_DENIED",
        )
        answer = steps[0]["result"]
        actor = self.verify_browser(answer.get("answeredBySession"), sessions)
        require(
            dt.datetime.fromisoformat(d["created"]).timestamp() - 1
            <= dt.datetime.fromisoformat(answer["answeredAt"]).timestamp()
            < d["expires"],
            "审批已过期",
            "STALE_REVISION",
        )
        args = parse_answer(d, payload, answer)
        return (
            dict(
                role="human", actor=actor, review_run=run["runId"],
                channel="t3-desktop" if actor.startswith("t3desktop_") else self.channel,
            ),
            dict(
                action="decision.apply",
                project=d["project"],
                args=args,
                request_id="t3." + fingerprint([run["runId"], row["id"]]),
            ),
        )


class Bridge:
    """待审投递的事实来源是研序事务。网络 I/O 一律在事务外，投递键跨重启稳定。"""

    delivery_kind = "delivery"

    def __init__(self, hub, transport):
        self.hub = hub
        if self.delivery_kind == "delivery":
            hub.t3 = transport
        hub.require_t3 = True
        self.t3 = transport
        self.last_probe = 0
        self.repaired = False
        self.cursor = 0

    def repair(self):
        with self.hub.store.tx(True) as db:
            for (pid,) in db.execute("SELECT id FROM projects").fetchall():
                c = self.hub.sysctx(db, pid)
                for d in c.items("decision", status="pending"):
                    if not c.items(self.delivery_kind, decision=d["id"]):
                        delivery(c, d, kind=self.delivery_kind)
                if self.delivery_kind != "delivery":
                    continue
                for item in c.items("wake", status="sending"):
                    c.update(
                        item,
                        status="unknown",
                        reason="中断前已开始投递，须核对会话，禁止重复唤起。",
                    )
        self.repaired = True

    def pending(self):
        with self.hub.store.tx() as db:
            todo = db.execute(
                "SELECT id,project FROM objects WHERE kind=? "
                "AND json_extract(data,'$.status') IN ('queued','sent','withdraw') "
                "AND json_extract(data,'$.retry_after')<=? ORDER BY rowid",
                (self.delivery_kind, time.time()),
            ).fetchall()
        return todo

    def payload(self, c, d, row):
        return make_payload(c, d, row, self.hub)

    def snapshot(self, pid, key, verify=False):
        with self.hub.store.tx() as db:
            c = self.hub.sysctx(db, pid)
            row = c.get(key, self.delivery_kind)
            d = c.get(row["decision"], "decision")
            live = (
                d["status"] == "pending"
                and d["expires"] > time.time()
                and row["status"] != "withdraw"
            )
            if not live:
                return row, d, None
            # 等待用户的过程中不必反复为每个候选读取 Git 和验证样例。
            return (
                row,
                d,
                self.payload(c, d, row) if verify or row["status"] == "queued" else {},
            )

    def change(self, pid, key, **values):
        with self.hub.store.tx(True) as db:
            c = self.hub.sysctx(db, pid)
            row = c.get(key, self.delivery_kind)
            if row["status"] in ("closed", "failed", "expired", "superseded"):
                if values.get("status") == "sent" and values.get("run"):
                    c.update(row, status="withdraw", run=values["run"])
                return
            if values.get("status") == "sent" and (
                row["status"] == "withdraw"
                or c.get(row["decision"], "decision")["status"] != "pending"
            ):
                values["status"] = "withdraw"
            if any(row.get(k) != v for k, v in values.items()):
                c.update(row, **values)
                c.event(
                    "t3.delivery",
                    key,
                    decision=row["decision"],
                    status=values.get("status"),
                    reason=values.get("reason"),
                )

    def reject(self, pid, key, err):
        with self.hub.store.tx(True) as db:
            c = self.hub.sysctx(db, pid)
            row = c.get(key, self.delivery_kind)
            d = c.get(row["decision"], "decision")
            if row["status"] not in ("queued", "sent") or d["status"] != "pending":
                return
            retry = (
                err.code
                in ("SCOPE_DENIED", "INVALID", "CONFLICT", "NEEDS_APPROVAL", "CAPABILITY_MISSING")
                and row["generation"] < 10
            )
            c.update(row, status="superseded" if retry else "failed", reason=err.message)
            c.event("t3.refused", key, reason=err.message, code=err.code)
            if retry and d["expires"] > time.time():
                delivery(c, d, row["generation"] + 1, err.message, kind=self.delivery_kind)
            elif err.code == "STALE_REVISION" or row["generation"] >= 10:
                self._expire_subject(c, d)
            else:
                c.event("t3.requires_review", key, decision=d["id"], reason=err.message)

    @staticmethod
    def _expire_subject(c, d):
        c.update(d, status="expired")
        c.event("decision.expired", d["id"], idea=d["idea"])
        from .reviews import ROUND_TYPES

        if d["type"] in ROUND_TYPES:
            r = c.get(d["subject"], "round")
            if r["status"] == "pending":
                c.update(r, status="expired")
        if d["type"] in ("inherit", "idea") and d["details"].get("new"):
            i = c.get(d["subject"], "idea")
            if i["status"] == "pending":
                c.update(i, status="draft")

    def expire(self, pid, key):
        with self.hub.store.tx(True) as db:
            c = self.hub.sysctx(db, pid)
            row = c.get(key, self.delivery_kind)
            d = c.get(row["decision"], "decision")
            if d["status"] == "pending" and d["expires"] <= time.time():
                self._expire_subject(c, d)
            if row["status"] != "withdraw":
                c.update(row, status="withdraw" if row.get("run") else "expired")
        if row.get("run"):
            run = self.t3.cli("workflow", "show", row["run"])["run"]
            if run["status"] in ("running", "waiting", "paused", "queued"):
                self.t3.cli(
                    "workflow", "cancel", row["run"], "--reason", "研序申请已失效", as_json=False
                )
            self.change(
                pid, key, status="expired" if d["status"] in ("pending", "expired") else "closed"
            )

    def poll(self):
        if not self.repaired:
            self.repair()
        todo = self.pending()
        runs = None
        sessions = None
        if not todo and (not self.t3.live or time.monotonic() - self.last_probe > 15):
            self.t3.cli("workflow", "questions")
            self.last_probe = time.monotonic()
        # 轮转防止单个应用的积压阻塞其他项目。
        todo = todo[self.cursor :] + todo[: self.cursor]
        self.cursor = (self.cursor + 16) % max(1, len(todo))
        for key, pid in todo[:16]:
            try:
                row, d, payload = self.snapshot(pid, key)
                if payload is None:
                    self.expire(pid, key)
                    continue
                if row["status"] == "queued":
                    run = self.t3.start(payload)
                    self.change(
                        pid,
                        key,
                        status="sent",
                        run=run,
                        submitted=now(),
                        payload_hash=fingerprint(payload),
                    )
                    continue
                if not runs:
                    runs = {r["runId"]: r for r in self.t3.cli("workflow", "list")}
                run = runs.get(row["run"])
                if run and run["status"] in ("running", "waiting", "queued"):
                    continue
                detail = self.t3.cli("workflow", "show", row["run"])
                status = detail["run"]["status"]
                if status in ("waiting", "running", "queued"):
                    continue
                require(status == "completed", "工作流已停止，申请重新投递", "CONFLICT")
                row, d, payload = self.snapshot(pid, key, verify=True)
                if payload is None:
                    self.expire(pid, key)
                    continue
                require(
                    row["payload_hash"] == fingerprint(payload),
                    "展示内容已变化，请重新核对",
                    "CONFLICT",
                )
                if sessions is None:
                    sessions = self.t3.cli("auth", "session", "list")
                auth, req = self.t3.receive(row, d, payload, detail, sessions)
                self.apply(auth, req)
            except Problem as err:
                self.reject(pid, key, err)
            except (TypeError, KeyError, ValueError, AttributeError):
                self.reject(pid, key, Problem("INVALID", "申请或回答格式无效，请重新确认"))

    def apply(self, auth, req):
        return self.hub.command(auth, req)

    def wake_loop(self, stop):
        from .t3_wake import service_events

        while not stop.is_set():
            try:
                service_events(self.hub, self.t3)
            except Exception as exc:
                self.t3.wake_error = type(exc).__name__
            stop.wait(1)

    def run(self, stop):
        pause = 1
        while not stop.is_set():
            try:
                self.poll()
                self.t3.live = True
                self.t3.info = "T3 已连接"
                pause = 1.8
            except Offline as exc:
                self.t3.live = False
                self.t3.info = str(exc) + "，待审已保留，正在重连"
                self.last_probe = 0
                pause = min(pause * 1.6, 20)
            except Exception as exc:
                self.t3.live = False
                self.t3.info = "T3 适配器等待复查 · " + type(exc).__name__
                pause = 5
            stop.wait(pause)
