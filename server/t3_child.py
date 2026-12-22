"""WSL 子进程入口。父服务意外退出时由 Linux 通知本次启动的 T3。"""

import ctypes
import os
import signal
import sys


def main():
    if len(sys.argv) != 4 or os.getuid() == 0:
        return 2
    parent = int(sys.argv[1])
    binary = sys.argv[2]
    port = int(sys.argv[3])
    if not 1024 <= port <= 65535 or not os.path.isabs(binary):
        return 2
    # PR_SET_PDEATHSIG。安装后复查父 PID，覆盖 exec 前后的竞态。
    if ctypes.CDLL(None).prctl(1, signal.SIGTERM, 0, 0, 0) != 0 or os.getppid() != parent:
        return 3
    os.execv(binary, [binary, "serve", "--port", str(port), "--host", "127.0.0.1"])


if __name__ == "__main__":
    sys.exit(main())
