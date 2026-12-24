"""Windows 适配器。只用本机官方 T3 CLI，限定为研序工作流和指定项目。"""

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

SOURCE = Path(__file__).resolve().parents[1]
PROVIDER = "acpRegistry_yanxu_center"
WORKFLOW = "yanxu-mobile"
NAME = "研序 · 科研中心"
TITLE = "科研待审与进度"
def executable():
    config=SOURCE/"local.json"
    if config.is_file():
        return Path(json.loads(config.read_text(encoding="utf-8-sig")).get("t3_exe") or "T3 Code (Beta).exe")
    return Path("T3 Code (Beta).exe")

EXE = executable()
CLI = EXE.parent / "resources" / "server.asar" / "apps/server/dist/bin.mjs"


def need(test, detail):
    if not test:
        raise RuntimeError(detail)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=2) if not isinstance(value, str) else value
    temp = path.with_suffix(".writing-" + uuid.uuid4().hex)
    temp.write_text(text + "\n", encoding="utf8")
    for attempt in range(5):
        try:
            os.replace(temp, path)
            return
        except PermissionError:
            time.sleep(0.1)
    raise RuntimeError("Windows 配置暂被占用")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


class Host:
    def __init__(self, test=None):
        self.test = test
        if test:
            need(re.fullmatch(r"phone-qa-[a-z0-9]{1,16}", test), "非法测试目录")
            self.base = SOURCE / "outputs" / test
            self.home = self.base / "t3"
        else:
            self.base = Path(os.environ["LOCALAPPDATA"]) / "Yanxu" / "mobile-v03"
            self.home = Path.home() / ".t3"
        self.workspace = self.base / "workspace"
        self.config = self.home / "userdata" / "settings.json"
        self.entry = self.base / "center_acp.py"
        self.doc = self.base / "summary.json"
        self.wf = self.home / "workflows" / (WORKFLOW + ".ts")
        self.ids = self.base / "mobile-ids.json"
        self.env = {
            **os.environ,
            "ELECTRON_RUN_AS_NODE": "1",
            "T3CODE_HOME": str(self.home),
            "T3CODE_DESKTOP_CLI_LAUNCHER": "1",
            "DO_NOT_TRACK": "1",
        }
        if test:
            self.env.update(
                HOME=str(self.base), USERPROFILE=str(self.base), CODEX_HOME=str(self.base / "codex")
            )

    def command(self, *args):
        return [str(EXE), str(CLI), *args]

    def cli(self, *args, as_json=True, data=None, timeout=16):
        p = subprocess.run(
            self.command(*args, *(["--json"] if as_json else [])),
            input=data,
            cwd=self.base if self.base.exists() else SOURCE,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=timeout,
        )
        if p.returncode:
            err = p.stderr.strip()
            if (
                args[:2] == ("thread", "start")
                and PROVIDER in args
                and "Model overview is not advertised" in err
                and "Advertised models: default" in err
            ):
                raise LookupError("T3 使用默认本地模型标识")
            if self.test:
                print("QA T3 " + "/".join(args[:2]) + " " + err[:320], file=sys.stderr)
            raise RuntimeError("Windows T3 的 " + "/".join(args[:2]) + " 操作暂不可用")
        return json.loads(p.stdout) if as_json else p.stdout.strip()

    def env_id(self):
        value = (self.home / "userdata" / "environment-id").read_text(encoding="utf8").strip()
        need(re.fullmatch("[a-zA-Z0-9_.-]{8,128}", value), "未知 T3 环境")
        return value

    def sessions(self):
        rows = self.cli("auth", "session", "list")
        result = []
        for x in rows:
            client = x.get("client") or {}
            if client.get("deviceType") != "mobile" or client.get("os") != "Android":
                continue
            if x.get("method") != "dpop-access-token" or x.get("subject") not in (
                "cloud-connect",
                "one-time-token",
            ):
                continue
            result.append(
                {
                    k: x.get(k)
                    for k in (
                        "sessionId",
                        "subject",
                        "scopes",
                        "method",
                        "connected",
                        "lastConnectedAt",
                        "expiresAt",
                        "issuedAt",
                    )
                }
            )
        return result

    def install(self):
        need(
            EXE.is_file() and (EXE.parent / "resources/server.asar").is_file(), "找不到本机 T3 安装"
        )
        if not self.test:
            need(self.config.is_file(), "没有找到 T3 用户配置")
            need(
                read(self.home / "userdata/server-runtime.json")["serverVersion"] == "0.1.17",
                "当前 T3 版本未验证",
            )
            need(self.sessions(), "未找到已配对的 Android 设备")
        config = read(self.config) if self.config.exists() else {}
        old = self.config.read_bytes() if self.config.exists() else None
        providers = config.setdefault("providerInstances", {})
        provider = dict(
            driver="acpRegistry",
            enabled=True,
            displayName="研序 · 本地进度",
            config=dict(
                source="local",
                commandPath=sys.executable,
                commandArgs=["-I", "-B", "-X", "utf8", str(self.entry), str(self.doc)],
            ),
        )
        other = providers.get(PROVIDER)
        need(
            not other
            or all(other.get("config", {}).get(k) == v for k, v in provider["config"].items()),
            "研序专用提供方名称已被占用",
        )
        if not config.get("workflowsEnabled") and self.wf.parent.exists():
            need(
                not [f for f in self.wf.parent.glob("*.ts") if f != self.wf],
                "还有未启用的其他工作流，不能连带激活",
            )
        src = (SOURCE / "t3" / "yanxu-mobile.ts").read_text(encoding="utf8")
        need(
            not self.wf.exists() or self.wf.read_text(encoding="utf8").strip() == src.strip(),
            "工作流名称冲突",
        )
        if old and not self.test:
            bak = (
                self.base
                / "backups"
                / (datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6])
            )
            bak.mkdir(parents=True)
            shutil.copyfile(self.config, bak / "settings.json")
            need((bak / "settings.json").read_bytes() == old, "配置备份复核失败")
            write(
                bak / "changes.json",
                dict(
                    preexisting=bool(other),
                    hash=hashlib.sha256(old).hexdigest(),
                    workflows=config.get("workflowsEnabled"),
                    existing_file=self.wf.exists(),
                ),
            )
        self.workspace.mkdir(parents=True, exist_ok=True)
        write(self.entry, (SOURCE / "t3" / "center_acp.py").read_text(encoding="utf8"))
        if not self.wf.exists():
            write(self.wf, src)
        if not self.doc.exists():
            write(self.doc, {"disabled": True})
        providers[PROVIDER] = other or provider
        config["workflowsEnabled"] = True
        if old is not None:
            need(self.config.read_bytes() == old, "T3 配置刚发生更改，请重试")
        write(self.config, config)
        check = read(self.config)
        need(check == config, "设置写入核验失败")
        return {"installed": True, "backed_up": old is not None, "provider": PROVIDER}

    def project(self):
        ids = read(self.ids) if self.ids.exists() else {}
        if not ids.get("project"):
            result = self.cli("project", "add", str(self.workspace), "--title", NAME, as_json=False)
            m = re.search(r"\bproject ([A-Za-z0-9_:-]{8,96})\b", result)
            need(m, "无法核对新增项目 ID")
            ids = {"project": m.group(1), "environment": self.env_id()}
            write(self.ids, ids)
        need(ids["environment"] == self.env_id(), "Windows T3 环境发生改变")
        return ids

    def center_info(self, ids):
        info = self.cli("thread", "show", ids["thread"])
        t = info["thread"]
        need(
            t.get("threadId") == ids["thread"]
            and t.get("projectId") == ids["project"]
            and t.get("providerInstanceId") == PROVIDER
            and t.get("model") in ("default", "overview")
            and not t.get("parentThreadId"),
            "科研中心会话归属异常，未向其他会话发送",
        )
        return info

    def start_or_update(self, doc, notify):
        ids = self.project()
        info = self.center_info(ids) if ids.get("thread") else None
        if info and info["thread"]["archived"]:
            # 原会话保留在归档内，只在同一项目创建新的本地 ACP 收件会话。
            need(not ids.get("pending"), "上次创建尚未核实")
            backup = self.base / "backups" / ("center-" + uuid.uuid4().hex[:12])
            backup.mkdir(parents=True)
            shutil.copyfile(self.ids, backup / self.ids.name)
            need(read(backup / self.ids.name) == ids, "科研中心记录已改变")
            ids["previous"] = ids.pop("thread")
            info = None
        write(self.doc, doc)
        if info and not notify:
            return {"stored": True, "ready": True}
        if not ids.get("thread"):
            rows = self.cli("thread", "list", "--project", ids["project"])
            owned = [
                r
                for r in rows
                if r.get("providerInstanceId") == PROVIDER and r.get("title") == TITLE
                and not r.get("archived") and r["threadId"] != ids.get("previous")
            ]
            if owned:
                need(len(owned) == 1 and ids.get("pending"), "存在未核对的同名会话")
                candidate = self.cli("thread", "show", owned[0]["threadId"])
                need(
                    ids.get("expected")
                    and any(
                        m.get("role") == "assistant" and ids["expected"] in m.get("text", "")
                        for m in candidate.get("messages", [])
                    ),
                    "无法核对首次摘要回执",
                )
                ids["thread"] = owned[0]["threadId"]
            else:
                need(
                    not ids.get("pending"),
                    "科研中心创建结果未知，暂停重复创建",
                )
                provider = read(self.config)["providerInstances"][PROVIDER]
                need(
                    provider["enabled"] and provider["driver"] == "acpRegistry"
                    and provider["config"]["source"] == "local"
                    and provider["config"]["commandArgs"] == [
                        "-I", "-B", "-X", "utf8", str(self.entry), str(self.doc)
                    ],
                    "科研中心本地提供方已改变，暂停创建",
                )
                ids["pending"] = True
                ids["expected"] = doc["mark"]
                write(self.ids, ids)

                def launch(model):
                    return self.cli(
                        "thread",
                        "start",
                        ids["project"],
                        "刷新",
                        "--title",
                        TITLE,
                        "--provider",
                        PROVIDER,
                        "--model",
                        model,
                        "--wait",
                        timeout=30,
                    )

                try:
                    result = launch("overview")
                except LookupError:
                    result = launch("default")
                need(result.get("status") == "completed", "本地摘要会话未完成")
                ids.update(thread=result["threadId"], pending=False)
                write(self.ids, ids)
        info = info or self.center_info(ids)
        t = info["thread"]
        need(
            not t["archived"]
            and not t.get("pendingRequestCount")
            and not t.get("activeRunId"),
            "科研中心会话不可用，未向其他会话发送",
        )
        replies = [m for m in info["messages"] if m.get("role") == "assistant"]
        seen = bool(replies and doc["mark"] in replies[-1].get("text", ""))
        if not seen:
            result = self.cli("thread", "send", ids["thread"], "刷新", "--wait", timeout=25)
            need(
                result.get("status") == "completed" and doc["mark"] in (result.get("reply") or ""),
                "摘要回读失败",
            )
        ids.update(pending=False, last=doc["mark"])
        write(self.ids, ids)
        return {"delivered": True, "dedup": seen}

    def operate(self, op, args):
        if op == "install":
            return self.install()
        if op == "project":
            return self.project()
        if op == "status":
            return {
                "sessions": self.sessions(),
                "env": self.env_id(),
                "connect": self.cli("status")["connect"]["enabled"],
            }
        if op == "sessions":
            return self.sessions()
        if op == "digest":
            return self.start_or_update(args["doc"], args["notify"])
        if op == "withdraw":
            write(self.doc, {"disabled": True})
            return {"disabled": True}
        if op == "questions":
            return [x for x in self.cli("workflow", "questions") if x.get("kind") == "research"]
        if op == "list":
            return self.cli("workflow", "list", "--tag", WORKFLOW, "--limit", "500")
        if op == "start":
            need(bool(re.fullmatch("[a-f0-9]{64}", args["key"])), "无效投递编号")
            text = json.dumps(args, ensure_ascii=False, separators=(",", ":"))
            need(len(text.encode("utf-16-le")) < 57000, "申请超出命令传输限制")
            return self.cli("workflow", "start", WORKFLOW, "--input", text, "--key", args["key"])
        if op in ("show", "cancel"):
            rid = args["run"]
            need(re.fullmatch(r"[a-zA-Z0-9_.:-]{8,128}", rid), "无效工作流编号")
            detail = self.cli("workflow", "show", rid)
            need(detail["run"]["workflow"] == WORKFLOW, "工作流归属不符")
            if op == "cancel":
                return self.cli(
                    "workflow",
                    "cancel",
                    rid,
                    "--reason",
                    "研序已在另一端处理或授权已失效",
                    as_json=False,
                )
            return detail
        raise RuntimeError("此操作未开放")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation")
    parser.add_argument("--test")
    opts = parser.parse_args()
    host = Host(opts.test)
    data = json.load(sys.stdin) if not sys.stdin.isatty() else {}
    result = host.operate(opts.operation, data)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(
            json.dumps({"error": str(e)[:170] if isinstance(e, RuntimeError) else type(e).__name__})
        )
        sys.exit(1)
