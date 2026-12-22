"""只能删除本次新建、已停止服务的 v02-e2e 隔离测试区。"""

import os
import re
import shutil
import sys
from pathlib import Path


def cleanup(name):
    root = (Path.home() / "research-hub-tests").resolve()
    if not re.fullmatch(r"v02-e2e-[0-9a-f]{10}", name):
        raise ValueError("需要隔离验收编号")
    p = root / name
    if (
        root.parent != Path.home()
        or not (root / ".research-tests").is_file()
        or p.is_symlink()
        or p.resolve().parent != root
        or (p / "state/control.sock").exists()
    ):
        raise ValueError("无法核对已停用的隔离目录")
    if p.is_dir():
        for folder, dirs, files in os.walk(p, followlinks=False):
            current = Path(folder)
            if not current.is_symlink() and current.resolve().is_relative_to(p):
                current.chmod(0o700)
        shutil.rmtree(p)


if __name__ == "__main__":
    cleanup(sys.argv[1])
