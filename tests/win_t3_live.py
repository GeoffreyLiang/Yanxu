"""Actual Windows T3/CLI and Codex against loopback-generated synthetic responses."""

import contextlib
import json
import hmac
import shutil
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path
from http.server import ThreadingHTTPServer
from ops.phone_host import Host, write
from server.win_t3 import NativeT3, NativeSync, NativeBridge
from server.win_ipc import gateway
from server import t3_socket, t3_wake
from server.rules import Problem
from server.reviews import wake
from server.rules import serial
from tests.offline_host import Synthetic
from tests.win_live import lab, BASE


@contextlib.contextmanager
def harness():
    host = Host("phone-qa-" + uuid.uuid4().hex[:9])
    assert not host.base.exists()
    host.install()
    fake_home = host.base / "codex"
    fake_home.mkdir(exist_ok=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), Synthetic) as stub:
        stub.desktop_proof = True
        threading.Thread(target=stub.serve_forever, daemon=True).start()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        (fake_home / "config.toml").write_text(
            f"""model_provider="local_fixture"
model="gpt-5.5"
check_for_update_on_startup=false
[features]
enable_mcp_apps=true
[analytics]
enabled=false
[model_providers.local_fixture]
name="Windows offline synthetic"
base_url="http://127.0.0.1:{stub.server_port}/v1"
wire_api="responses"
requires_openai_auth=false
request_max_retries=0
stream_max_retries=0
[windows]
sandbox="unelevated"
""",
            encoding="utf8",
        )
        cfg = json.loads(host.config.read_text(encoding="utf-8-sig"))
        exe = shutil.which("codex.exe")
        assert exe and not (fake_home / "auth.json").exists()
        cfg["providerInstances"]["codex"] = dict(
            driver="codex",
            enabled=True,
            config=dict(binaryPath=exe, homePath=str(fake_home)),
        )
        write(host.config, cfg)
        host.env = {
            k: v
            for k, v in host.env.items()
            if not any(
                w in k.upper()
                for w in (
                    "API_KEY",
                    "TOKEN",
                    "SECRET",
                    "PROXY",
                    "OPENAI",
                    "AUTHORIZATION",
                )
            )
        }
        host.env.update(
            CODEX_HOME=str(fake_home),
            NO_PROXY="127.0.0.1,localhost",
            HOME=str(host.base),
            USERPROFILE=str(host.base),
        )
        with lab(False) as (hub, pid, cmd, setup):
            setup("YX04_ALPHA")
            setup("YX04_BETA")
            with hub.store.tx(True) as db:
                c = hub.sysctx(db, pid)
                c.save_project(dict(fixture=False), c.project()["revision"])
            t3 = NativeT3(hub.store.root, "gpt-5.5", host)
            t3.install()
            NativeBridge(hub, t3)
            with gateway(hub), (host.base / "service.log").open("wb") as log:
                svc = subprocess.Popen(
                    host.command(
                        "serve",
                        "--port",
                        str(port),
                        "--host",
                        "127.0.0.1",
                        "--no-browser",
                    ),
                    env=host.env,
                    cwd=host.workspace,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=log,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                print("test", host.test, flush=True)
                try:
                    for _ in range(50):
                        t3.refresh()
                        if t3.port:
                            break
                        time.sleep(0.3)
                    assert t3.port == port
                    yield host, hub, pid, t3
                finally:
                    svc.terminate()
                    svc.wait(15)
                    stub.shutdown()


def main():
    with harness() as (host, hub, pid, t3):
        sync = NativeSync(hub)
        sync.sync()
        print("sync", sync.errors, flush=True)
        with hub.store.tx() as db:
            bindings = hub.sysctx(db, pid).items("binding", active=True)
        assert len(bindings) == 3 and not sync.errors
        sync.sync()
        with sync.work.session(write=False) as token:
            shell = sync.work.shell(token)
            ids = {b["thread"] for b in bindings}
            rows = [t for t in shell["threads"] if t["id"] in ids]
            assert len(rows) == 3 and all(
                r["status"] == "idle" and not r["itemCount"] for r in rows
            )
            print(
                "empty",
                [(r["title"], bool(r["worktreePath"])) for r in rows],
                flush=True,
            )
        checks = []
        for b, marker in zip(
            [b for b in bindings if b["idea"]], ["YX04_ALPHA", "YX04_BETA"]
        ):
            result = t3.cli(
                "thread",
                "send",
                b["thread"],
                "-",
                "--wait",
                data="检查当前 Idea",
                timeout=90,
            )
            print(
                "send",
                result.get("status"),
                str(result.get("reply", ""))[:170],
                flush=True,
            )
            assert (
                marker in result.get("reply", "")
                and result.get("status") == "completed"
            )
            checks.append(marker)
        with hub.store.tx() as db:
            c = hub.sysctx(db, pid)
            assert len(c.items("binding")) == 3
            manager = next(b for b in bindings if not b["idea"])
            first, other = [b for b in bindings if b["idea"]]
            v = c.items("variant", idea=first["idea"])[0]

        def operation(b, op, **kw):
            key = hmac.digest(
                t3.proof.read_bytes(), b["thread"].encode(), "sha256"
            ).hex()
            return t3_socket.execute(hub, dict(op=op, key=key, args=kw))

        checkout = operation(first, "workspace", variant=v["id"], operation="checkout")
        folder = Path(checkout["directory"])
        assert folder.is_relative_to(
            Path(operation(first, "summary")["workspace"]["directory"])
        )
        (folder / "local_test.py").write_text("print(32)", encoding="utf8")
        assert operation(
            first, "workspace", variant=v["id"], operation="diff", commit=v["commit"]
        )["changed"] == ["local_test.py"]
        for b in [manager, other]:
            try:
                operation(b, "workspace", variant=v["id"], operation="checkout")
            except Problem as ex:
                assert ex.code == "SCOPE_DENIED"
            else:
                raise AssertionError("unexpected permission")
        committed = operation(
            first,
            "workspace",
            variant=v["id"],
            operation="commit",
            commit=v["commit"],
            reason="synthetic",
        )
        assert committed["saved"]["commit"] != v["commit"]
        with hub.store.tx(True) as db:
            c = hub.sysctx(db, pid)
            wake(c, first["idea"], 4242, first["id"], "decision")
        t3_wake.service_events(hub, t3)
        with hub.store.tx() as db:
            assert (
                hub.sysctx(db, pid).items("wake", event=4242)[0]["status"]
                == "delivered"
            )
        print("PASS local draft, scope, commit, automatic wake", flush=True)
        assert host.test
        title = "YXWIN_" + uuid.uuid4().hex[:7]
        proposal = operation(
            first,
            "research",
            action="direction.request",
            params=dict(
                revision=1, changes=dict(goal="isolated updated goal"), why=title
            ),
        )["data"]
        bridge = NativeBridge(hub, t3)
        bridge.poll()
        with hub.store.tx() as db:
            c = hub.sysctx(db, pid)
            delivery = c.items("delivery", decision=proposal["id"])
            assert (
                len(delivery) == 1
                and delivery[0]["status"] == "sent"
                and not c.items("phone_delivery")
            )
        bridge.poll()
        assert (
            len(
                [
                    x
                    for x in t3.cli("workflow", "list")
                    if x["runId"] == delivery[0]["run"]
                ]
            )
            == 1
        )
        daily = json.loads(
            (Host().home / "userdata/server-runtime.json").read_text(encoding="utf8")
        )
        subprocess.run(
            ["node.exe", str(BASE / "web/win-workflow.mjs")],
            input=serial(
                dict(
                    entry=t3.pair(), port=t3.port, title=title, dailyPort=daily["port"]
                )
            ).encode(),
            check=True,
            timeout=45,
        )
        for _ in range(8):
            bridge.poll()
            with hub.store.tx() as db:
                c = hub.sysctx(db, pid)
                review = c.get(proposal["id"])
                if review["status"] == "approved":
                    assert c.get(first["idea"])["goal"] == "isolated updated goal"
                    assert review["via"] == "t3-browser"
                    break
            time.sleep(0.4)
        else:
            raise RuntimeError("未回读浏览器决定")
        print("PASS Windows T3 native single workflow round trip")
        (BASE / "outputs/win-native/t3.json").write_text(
            serial(
                dict(
                    empty=3,
                    agent_checks=checks,
                    real_t3=True,
                    model="offline",
                    draft=True,
                    scope=True,
                    automatic_wake=True,
                    web_approval=True,
                )
            ),
            encoding="utf8",
        )


if __name__ == "__main__":
    main()
