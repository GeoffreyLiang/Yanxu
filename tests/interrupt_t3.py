"""仅为网页验收模拟研序专用 T3 进程异常退出，先核验可执行文件和监听参数。"""

from pathlib import Path
import os
import re
import signal
import sys

lab = (Path.home() / "research-hub-tests").resolve()
name = sys.argv[1]
if not re.fullmatch(r"v02-e2e-[0-9a-f]{10}", name) or not (lab / ".research-tests").is_file():
    raise ValueError("非独立验收实例")
runtime = (lab / name / "state" / "t3-runtime" / "t3-0.1.17-linux-x64" / "t3").resolve()
if not runtime.is_relative_to(lab / name):
    raise ValueError("测试运行时越界")
owned = []
for proc in Path("/proc").glob("[0-9]*"):
    try:
        if (proc / "exe").readlink() != runtime:
            continue
        cmd = (proc / "cmdline").read_bytes().decode().split("\0")
        if (
            cmd[1:6] == ["serve", "--port", "18462", "--host", "127.0.0.1"]
            and proc.stat().st_uid == os.getuid()
        ):
            owned.append(int(proc.name))
    except (OSError, UnicodeError):
        pass
if len(owned) != 1:
    raise ValueError("无法唯一核实验收用进程，终止测试")
with os.fdopen(os.pidfd_open(owned[0]), "rb", buffering=0) as fd:
    if (Path("/proc") / str(owned[0]) / "exe").readlink() != runtime:
        raise ValueError("进程已变化")
    signal.pidfd_send_signal(fd.fileno(), signal.SIGTERM)
