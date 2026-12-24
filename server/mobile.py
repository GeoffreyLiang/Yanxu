"""用 Android T3 的原生工作流详情审批，和独立网页端共享同一份决定。

Windows 端的本地 ACP 只负责汇总和链接。它无法接受审批、访问数据库或调用模型。
"""

from __future__ import annotations
import argparse
import datetime as dt
import hmac
import json
import os
import sys
from pathlib import Path
import re
import subprocess
import threading
import time
from urllib.parse import urlencode

from .rules import Problem, fingerprint, require, serial
from .reviews import LABELS
from .safety import scrub
from .storage import now, secure_hash
from .t3_bridge import T3, Bridge, Offline

BASE = Path(__file__).resolve().parents[1]
DAILY = Path.home() / "research-hub"
TESTS = Path.home() / "research-hub-tests"


def eligible(row):
    return bool(
        row.get("sessionId")
        and row.get("method") == "dpop-access-token"
        and row.get("subject") in ("one-time-token", "cloud-connect")
        and "orchestration:operate" in row.get("scopes", [])
        and dt.datetime.fromisoformat(row["expiresAt"]).timestamp() > time.time()
    )


def mobile_id(env, row):
    return fingerprint([env, row["sessionId"], row["method"], row["subject"]])


def win(op, data=None, test=None, timeout=35):
    # 不传 Shell 字符串，申请正文仅通过管道到本地 Windows 适配器。
    try:
        path = str(BASE / "ops/phone_host.py") if os.name=="nt" else subprocess.check_output(
            ["wslpath", "-w", str(BASE / "ops/phone_host.py")], text=True
        ).strip()
        if os.name=="nt":
            python=sys.executable
        else:
            profile=json.loads((BASE / "local.json").read_text(encoding="utf-8-sig"))
            python=profile.get("windows_python") or "python.exe"
        cmd = [python, "-I", "-B", "-X", "utf8", path, op]
        if test:
            cmd += ["--test", test]
        p = subprocess.run(
            cmd,
            input=serial(data or {}),
            text=True,
            encoding="utf8",
            errors="replace",
            capture_output=True,
            timeout=timeout,
        )
        result = json.loads(p.stdout)
        if p.returncode:
            raise Offline(result.get("error", "Windows T3 不可用"))
        return result
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise Offline("无法连接日常 T3，请检查桌面应用是否在线") from exc


def save(path, config):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8") as f:
        if os.name!="nt":
            os.fchmod(f.fileno(), 0o600)
        f.write(serial(config))
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def initialize(root, test=None):
    daily=DAILY
    if os.name=="nt":
        from .win_host import daily_root
        daily=daily_root()
    require(
        (not test and root==daily)
        or (
            test
            and root.parent == TESTS
            and root.name.startswith("v03-")
            and test.startswith("phone-qa-")
        ),
        "禁止连接演练区或未知数据库",
    )
    path = root / "state" / "android.json"
    require(
        (root / "state/.research-hub").exists() and not path.exists(), "未找到日常根或已有设备配置"
    )
    state = win("status", test=test)
    devices = [r for r in state["sessions"] if eligible(r)]
    require(len(devices) == 1 or test, "未找到唯一的已配对 Android 终端")
    config = {
        "enabled": True,
        "env": state["env"],
        "created": now(),
        "epoch": os.urandom(16).hex(),
        "pin": mobile_id(state["env"], devices[0]) if devices else secure_hash("isolated-" + test),
        "probe": "pending",
        "test": test,
        "generation": 1,
        "last_result": "等待安卓收件确认",
    }
    save(path, config)
    return {"device": "Android", "hint": config["pin"][:8], "connect": state["connect"]}


class Desktop(T3):
    workflow = "yanxu-mobile"
    channel = "t3-android"

    def __init__(self, path):
        self.path = path
        self.cfg = json.loads(path.read_text(encoding="utf8"))
        self.test = self.cfg.get("test")
        self.live = False
        self.env_id = self.cfg["env"]
        self.candidate = None
        self.checked = 0
        self.native = False
        self.online = False
        self.valid = False
        self.connect = False

    def call(self, op, args=None):
        return win(op, args, self.test)

    def sync(self):
        result = self.call("status")
        require(result["env"] == self.env_id, "日常 T3 环境已更换，连接已锁定", "SCOPE_DENIED")
        rows = [r for r in result["sessions"] if eligible(r)]
        current = [r for r in rows if mobile_id(self.env_id, r) == self.cfg.get("pin")]
        online = [r for r in rows if r.get("connected")]
        self.candidate = mobile_id(self.env_id, online[0]) if len(online) == 1 else None
        self.valid = bool(current) or bool(self.test)
        last = current[0].get("lastConnectedAt") if current else None
        try:
            recent = (
                last
                and (
                    dt.datetime.now(dt.timezone.utc)
                    - dt.datetime.fromisoformat(last.replace("Z", "+00:00"))
                ).total_seconds()
                < 300
            )
        except (TypeError, ValueError):
            recent = False
        self.online = bool(current and (current[0].get("connected") or recent))
        self.connect = bool(result["connect"])
        self.checked = time.monotonic()
        return rows

    def cli(self, *args, **kwargs):
        pair = args[:2]
        if pair == ("auth", "session"):
            return self.call("sessions")
        require(args[0] == "workflow", "仅允许科研工作流")
        op = args[1]
        if op == "start":
            return self.call("start", json.loads(args[4]))
        if op in ("show", "cancel"):
            return self.call(op, {"run": args[2]})
        require(op in ("list", "questions"), "未知手机工作流操作")
        return self.call("list")

    def verify_browser(self, session, sessions):
        record = next((r for r in sessions if r.get("sessionId") == session), None)
        require(
            self.cfg["enabled"]
            and record
            and eligible(record)
            and hmac.compare_digest(mobile_id(self.env_id, record), self.cfg["pin"]),
            "仅接受已授权 Android 设备的原生回复。其他端请从研序网页处理。",
            "SCOPE_DENIED",
        )
        return "android_" + self.cfg["pin"][:20]


def plain(value, limit=64):
    # 聊天内容仅允许自身产生的工作流链接，禁止项目标题注入外链和格式。
    return re.sub(r"[^\w\u4e00-\u9fff ，。（）·：、%+−\-]", " ", scrub(str(value))).strip()[:limit]


def mobile_link(env, rid):
    require(
        re.fullmatch("[A-Za-z0-9_.:-]{8,128}", env) and re.fullmatch("[A-Za-z0-9_.:-]{8,128}", rid),
        "T3 地址无效",
    )
    return "/workflows?" + urlencode({"env": env, "run": rid})


def phone_payload(payload):
    payload["question"] = payload["question"].replace("　｜　", "\n")
    for choice in payload["choices"]:
        choice["description"] = choice["description"].replace(
            "按 Ctrl+Enter", "填好后再点一次该选项"
        )
    return payload


class Phone(Bridge):
    delivery_kind = "phone_delivery"

    @classmethod
    def open(cls, hub):
        root = hub.store.root
        path = root / "state" / "android.json"
        if not path.is_file() or path.is_symlink():
            return None
        allow_test = root.parent == TESTS and root.name.startswith("v03-")
        if root != DAILY and not allow_test and not (os.name=="nt" and getattr(hub.store,"native_daily",False)):
            return None
        remote = Desktop(path)
        remote.native = bool(getattr(hub.t3,"native",False))
        require(bool(remote.test) == allow_test, "不可将演练、验收和正式环境交叉连接")
        return cls(hub, remote)

    def __init__(self, hub, remote):
        super().__init__(hub, remote)
        self.guard = threading.RLock()
        self.cfg = remote.cfg
        self.reason = "正在连接 Windows T3"
        self.pending_count = 0
        self.last_sync = None
        self.force = threading.Event()
        self.last_write = 0
        self.last_fingerprint = None
        self.center_ready = False
        hub.phone = self
        self.repair()

    @property
    def enabled(self):
        return self.cfg["enabled"]

    def public(self):
        active = self.enabled and self.t3.valid
        hint = self.cfg.get("pin") if active else self.t3.candidate
        return dict(
            available=True,
            device="Android",
            enabled=self.enabled,
            paired=active,
            connected=self.t3.online if active else bool(self.t3.candidate),
            connect_enabled=self.t3.connect,
            needs_pair=not active,
            device_hint=(hint or "")[:8],
            thread_ready=active and self.center_ready and bool(self.cfg.get("published")),
            reason=self.reason,
            last_sync=self.last_sync,
            pending=self.pending_count,
            last_result=self.cfg.get("last_result", ""),
            via="native-workflow",
            note="Android 原生工作流详情可处理申请，聊天文字不会执行审批",
        )

    def persist(self, **fields):
        self.cfg.update(fields)
        save(self.t3.path, self.cfg)

    def reset(self, enabled, target):
        self.persist(
            enabled=enabled,
            pin=target,
            published="",
            announced=[],
            epoch=os.urandom(16).hex(),
            generation=self.cfg["generation"] + 1,
            probe="disabled",
            last_result="设备已重新授权" if enabled else "手机授权已撤销",
        )
        with self.hub.store.tx(True) as db:
            for (pid,) in db.execute("SELECT id FROM projects").fetchall():
                c = self.hub.sysctx(db, pid)
                for row in c.items(self.delivery_kind):
                    if row["status"] in ("queued", "sent"):
                        c.update(
                            row,
                            status="withdraw" if row.get("run") else "closed",
                            reason="已撤销绑定",
                        )
                c.event("phone.paired" if enabled else "phone.revoked", pid)
        if enabled:
            self.repaired = False
        self.force.set()

    def repair(self):
        from .reviews import delivery
        if getattr(self.hub.t3,"native",False):
            self.repaired=True
            return

        with self.hub.store.tx(True) as db:
            for (pid,) in db.execute("SELECT id FROM projects").fetchall():
                c = self.hub.sysctx(db, pid)
                for d in c.items("decision", status="pending"):
                    items = c.items(self.delivery_kind, decision=d["id"])
                    if not any(r["status"] in ("queued", "sent", "failed") for r in items):
                        delivery(c, d, kind=self.delivery_kind)
        self.repaired = True

    def manage(self, body):
        action = body.get("action")
        require(action in ("status", "refresh", "revoke", "pair"), "无效设备操作")
        with self.guard:
            if action == "revoke":
                self.reset(False, "")
                self.t3.valid = False
                self.reason = "已停止投递，原网页审批仍可用"
                self.force.set()
                return self.public()
            self.t3.sync()
            if action == "pair":
                target = self.t3.candidate
                require(
                    target and target[:8] == body.get("device_hint"),
                    "请确保只有一台获准的 Android 设备在线并重新核对",
                    "STALE_REVISION",
                )
                self.reset(True, target)
                self.t3.valid = True
                self.t3.online = True
                self.repaired = False
                self.force.set()
            if action == "refresh":
                require(self.enabled and self.t3.valid, "请先授权 Android 设备")
                self.persist(published="")
                self.force.set()
            return self.public()

    def payload(self, c, d, row):
        payload = phone_payload(super().payload(c, d, row))
        payload["key"] = fingerprint(
            [self.cfg.get("epoch"), self.cfg["generation"], payload["key"]]
        )
        require(
            len(serial(payload).encode("utf-16-le")) < 55000,
            "申请过长，请在研序网页处理或拆分清单",
            "PHONE_TOO_LARGE",
        )
        return payload

    def reject(self, pid, key, err):
        # 错误设备、过长请求或客户端错误均不允许让网页端的待审意外失效。
        from .reviews import delivery

        with self.hub.store.tx(True) as db:
            c = self.hub.sysctx(db, pid)
            row = c.get(key, self.delivery_kind)
            d = c.get(row["decision"], "decision")
            if row["status"] not in ("queued", "sent") or d["status"] != "pending":
                return
            retry = (
                err.code
                in ("SCOPE_DENIED", "INVALID", "CONFLICT", "NEEDS_APPROVAL", "CAPABILITY_MISSING")
                and row["generation"] < 5
            )
            c.update(row, status="superseded" if retry else "failed", reason=err.message)
            c.event("phone.refused", key, reason=err.message, code=err.code)
            if retry:
                delivery(c, d, row["generation"] + 1, err.message, kind=self.delivery_kind)
        with self.guard:
            self.persist(last_result="未执行 · " + err.message)

    def apply(self, auth, req):
        with self.guard:
            require(
                self.enabled
                and self.t3.valid
                and auth["actor"] == "android_" + self.cfg["pin"][:20],
                "接入设备已更换",
                "SCOPE_DENIED",
            )
            with self.hub.store.tx() as db:
                c = self.hub.sysctx(db, req["project"])
                rows = c.items(
                    self.delivery_kind, decision=req["args"]["id"], run=auth["review_run"]
                )
                require(
                    len(rows) == 1
                    and rows[0]["status"] in ("sent", "closed")
                    and rows[0].get("reason") != "已撤销绑定",
                    "原投递已撤销",
                    "SCOPE_DENIED",
                )
            result = self.hub.command(auth, req)
            self.persist(
                last_result="手机已回读 · "
                + plain(result["title"])
                + " · "
                + {"approved": "已批准", "answered": "已答复", "rejected": "已驳回"}.get(
                    result["status"], "已处理"
                )
            )
            return result

    def receipt(self):
        # 首次安装只送一条测试待审，不向项目数据库写入研究决定。
        check = self.cfg.get("probe")
        if check not in ("pending", "sent"):
            return
        key = fingerprint([self.cfg["env"], self.cfg["created"], "receipt"])
        spec = {
            "key": key,
            "title": "研序 · 安卓收件测试",
            "question": "这是一条合成测试，确认手机能打开待审并回传结果。不会启动实验、授权模型或消耗 GPU。",
            "choices": [
                {
                    "value": "已收到",
                    "description": "仅确认这台安卓手机能处理研序待审",
                    "requireReason": False,
                }
            ],
        }
        if check == "pending":
            run = self.t3.start(spec)
            with self.guard:
                self.persist(probe="sent", probe_id=run)
            return
        result = self.t3.cli("workflow", "show", self.cfg["probe_id"])
        run = result["run"]
        if run["status"] in ("paused", "waiting", "running", "queued"):
            return
        try:
            require(
                run["status"] == "completed"
                and run["result"]["key"] == key
                and run["runId"] == self.cfg["probe_id"]
                and run["workflow"] == self.t3.workflow,
                "未完成确认",
            )
            a = run["result"]["answer"]
            require(
                len(result["steps"]) == 1
                and result["steps"][0]["result"] == a
                and result["steps"][0]["kind"] == "ask"
                and a["choice"] == "已收到",
                "未接受该回复",
            )
            self.t3.verify_browser(a.get("answeredBySession"), self.t3.call("sessions"))
            state, message = "verified", "已收到这台 Android 设备的测试回复"
        except (Problem, KeyError, TypeError, AttributeError):
            state, message = "unverified", "未收到获准 Android 设备的测试回复"
        with self.guard:
            self.persist(probe=state, last_result=message)

    def summary(self):
        env = self.cfg["env"]
        links = []
        report = []
        notices = []
        if self.cfg.get("probe") == "sent":
            links.append(
                "[安卓收件测试 · 点这里确认](" + mobile_link(env, self.cfg["probe_id"]) + ")"
            )
        with self.hub.store.tx() as db:
            projects = db.execute("SELECT id FROM projects ORDER BY created DESC").fetchall()
            for (pid,) in projects:
                c = self.hub.sysctx(db, pid)
                project = c.project()
                project_name = plain(project["name"])
                tasks = c.items("task")
                ideas = c.items("idea")
                progress = [f"**{project_name}** · {len(ideas)} 个想法"]
                counts = {
                    key: sum(t["status"] in states for t in tasks)
                    for key, states in [
                        ("完成", ("succeeded",)),
                        ("执行", ("running", "leased")),
                        ("排队", ("queued",)),
                        ("异常", ("unknown", "failed")),
                    ]
                }
                progress.append(" · ".join(f"{k} {v}" for k, v in counts.items()))
                for i in ideas:
                    work = [t for t in tasks if t["idea"] == i["id"]]
                    state = work[-1]["status"] if work else i["status"]
                    title = {
                        "active": "研究中",
                        "draft": "草稿",
                        "pending": "待审",
                        "archived": "归档",
                        "shelved": "搁置",
                        "succeeded": "已完成",
                        "failed": "失败",
                        "queued": "排队",
                        "running": "执行中",
                        "leased": "准备中",
                        "unknown": "待核实",
                        "cancelled": "已停",
                    }.get(state, state)
                    line = "• " + plain(i["name"], 40) + " · " + plain(title)
                    if work:
                        t = work[-1]
                        line += f" · 第 {len(work)} 次"
                        if t.get("metrics"):
                            line += " · " + " / ".join(
                                plain(k, 20) + " " + plain(v, 20)
                                for k, v in list(t["metrics"].items())[:3]
                            )
                        if t.get("status") in ("failed", "unknown"):
                            line += " · " + plain(t.get("reason", ""), 48)
                    progress.append(line)
                closed = [
                    x
                    for x in c.items("decision")
                    if x.get("via") and x["status"] in ("answered", "approved", "rejected")
                ]
                if closed:
                    recent = max(closed, key=lambda x: x.get("decided", ""))
                    progress.append(
                        "最近决定 · "
                        + plain(recent["title"], 45)
                        + " · "
                        + {"answered": "已答复", "approved": "已批准", "rejected": "已驳回"}[
                            recent["status"]
                        ]
                    )
                report.append("  \n".join(progress))
                names = {i["id"]: plain(i["name"], 38) for i in ideas}
                deliveries = {x["decision"]: x for x in c.items("delivery" if getattr(self.hub.t3,"native",False) else self.delivery_kind)}
                for d in c.items("decision", status="pending"):
                    if d["expires"] <= time.time():
                        continue
                    label = " · ".join(filter(None, (
                        project_name, names.get(d["idea"]), LABELS.get(d["type"], "待审"),
                        plain(d["title"]),
                    )))
                    row = deliveries.get(d["id"], {})
                    if row.get("status") == "sent":
                        link = mobile_link(env, row["run"])
                        links.append("[" + label + "](" + link + ")")
                        notices.append(row["run"])
                    elif row.get("status") == "failed":
                        links.append(label + "（手机详情投递失败，请在电脑研序查看）")
                        notices.append("failed-" + d["id"])
                    else:
                        links.append(label + "（手机详情正在同步）")
                        notices.append("queued-" + d["id"])
        count = len(links)
        head = f"## 研序 · {count} 项待处理"
        pending = (
            head
            + "\n\n"
            + (
                "\n\n".join(f"{n}. {x}" for n, x in enumerate(links, 1))
                if links
                else "当前没有待审事项。"
            )
        )
        if count:
            pending += "\n\n请打开对应链接核对并处理。聊天回复不会执行审批。"
        material = "## 项目进度\n\n" + ("\n\n".join(report) or "尚无项目。")
        mark = "YX-" + fingerprint([pending, material])[:10]
        material += "\n\n发送「刷新」查看最新待审与进度。  \n" + mark
        doc = dict(at=time.time(), pending=pending, progress=material, mark=mark)
        return doc, count, notices

    def publish(self):
        doc, count, notices = self.summary()
        self.pending_count = count
        known = self.cfg.get("announced", [])
        # 已读状态、审批结束、进度变化和队列轮询都不生成新的聊天提醒。
        added = set(notices) - set(known)
        notify = not self.cfg.get("published") or any(
            not item.startswith("queued-") for item in added
        )
        if (
            notify
            or self.last_fingerprint != doc["mark"]
            or time.monotonic() - self.last_write > 40
        ):
            with self.guard:
                if not self.enabled or not self.t3.valid:
                    return
                response = self.t3.call("digest", dict(doc=doc, notify=notify))
                if notify:
                    require(response.get("delivered"), "摘要尚未送达")
                    self.persist(published=doc["mark"], announced=notices)
                elif set(known) != set(notices):
                    self.persist(announced=notices)
                self.center_ready = bool(response.get("delivered") or response.get("ready"))
                self.last_fingerprint = doc["mark"]
                self.last_write = time.monotonic()
        self.last_sync = now()
        self.reason = "已同步到 Windows「研序 · 科研中心 → 科研待审与进度」"

    def run(self, stop):
        pause = 3
        disabled_written = False
        while not stop.is_set():
            try:
                if self.enabled and (
                    time.monotonic() - self.t3.checked > 40 or self.force.is_set()
                ):
                    self.t3.sync()
                if self.enabled and self.t3.valid:
                    disabled_written = False
                    try:
                        if not getattr(self.hub.t3,"native",False) and (not self.repaired or self.pending()):
                            self.poll()
                        self.receipt()
                    finally:
                        # 单个工作流故障不能阻止其他项目已就绪的链接发到收件会话。
                        self.publish()
                    pause = 4
                else:
                    self.reason = (
                        "请在看板重新核对 Android 设备" if self.enabled else "手机授权已撤销"
                    )
                    if not disabled_written:
                        self.t3.call("withdraw")
                        disabled_written = True
                    for key, pid in self.pending():
                        with self.hub.store.tx() as db:
                            obj = self.hub.sysctx(db, pid).get(key)
                        if obj["status"] == "withdraw":
                            self.expire(pid, key)
                    pause = 5
            except (Offline, Problem) as exc:
                self.center_ready = False
                self.reason = str(exc)[:110] + " · 本地待审已保留"
                pause = min(45, pause * 1.5)
            except Exception as exc:
                self.center_ready = False
                self.reason = "手机同步待复查 · " + type(exc).__name__
                pause = 12
            for _ in range(int(pause * 4)):
                if stop.wait(0.25) or self.force.is_set():
                    break
            self.force.clear()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["init", "status"])
    parser.add_argument("--root", default=str(DAILY))
    parser.add_argument("--test")
    options = parser.parse_args()
    root = Path(options.root).expanduser().resolve()
    if options.action == "init":
        print(serial(initialize(root, options.test)))
    else:
        data = json.loads((root / "state/android.json").read_text())
        print(
            serial(
                {key: data.get(key) for key in ("enabled", "probe", "last_result", "generation")}
            )
        )


if __name__ == "__main__":
    main()
