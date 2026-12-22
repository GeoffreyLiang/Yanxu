"""Windows 隔离端到端测试，使用真实 T3，可选交互端。"""

from pathlib import Path
import subprocess
import sys
import time

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "ops"))
from phone_host import Host  # noqa: E402


def run(name):
    host = Host(name)
    installed = host.install()
    print(installed, flush=True)
    proc = subprocess.Popen(
        host.command("serve", "--port", "18478", "--host", "127.0.0.1", "--no-browser"),
        env=host.env,
        cwd=host.workspace,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        for t in range(60):
            if proc.poll() is not None:
                raise RuntimeError("服务启动失败")
            if (host.home / "userdata/server-runtime.json").exists():
                try:
                    host.cli("workflow", "questions")
                    break
                except RuntimeError:
                    pass
            time.sleep(0.35)
        print("ready", host.project()["project"][:6], flush=True)
        for _ in range(1500):
            if (host.base / "stop").exists():
                break
            time.sleep(0.5)
    finally:
        proc.terminate()
        proc.wait(10)


if __name__ == "__main__":
    run(sys.argv[1])
