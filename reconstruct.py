"""在研究者自己的模型环境里运行，直接把本次可视化结果写进研序分配的空目录。"""

import argparse
import contextlib
import fnmatch
import json
import os
import subprocess
import sys
from pathlib import Path

from server.output_contract import MAX_FILES, MAX_RECEIPT, evaluation_file, measure


def _linked(p):
    return p.is_symlink() or getattr(p, "is_junction", lambda: False)()


def _files(root, include):
    files = []
    for folder, dirs, names in os.walk(root, onerror=_raise):
        base = Path(folder)
        if any(_linked(base / d) for d in dirs):
            raise ValueError("输出目录中出现链接，停止登记")
        for name in names:
            path = base / name
            rel = path.relative_to(root).as_posix()
            if not evaluation_file(rel) or (
                include and not any(fnmatch.fnmatchcase(rel, pat) for pat in include)
            ):
                continue
            if _linked(path) or not path.is_file():
                raise ValueError("拒绝登记链接或特殊文件")
            with path.open("rb") as stream:
                files.append({"path": rel, **measure(stream)})
            if len(files) > MAX_FILES:
                raise ValueError("单版文件数超限，请按数据划分分组")
    if not files:
        raise ValueError("没有可登记的非空重建或可视化文件，未申请清理")
    return sorted(files, key=lambda x: x["path"])


def _raise(exc):
    raise exc


@contextlib.contextmanager
def reconstruction_output(directory, *, include=()):
    """仅在 with 块正常退出并核对完文件后发布成功回执。适用于直接嵌入模型脚本。"""
    output = Path(directory).absolute()
    root = output.parent
    if output.name != "output" or _linked(output) or _linked(root) or not output.is_dir():
        raise ValueError("请使用看板分配的本版本 output 目录")
    request = json.loads((root / "request.json").read_text(encoding="utf8"))
    if (
        request.get("format") != "yanxu-reconstruction-v1"
        or request.get("id") != root.name
        or (root / "completed.json").exists()
        or any(output.iterdir())
    ):
        raise ValueError("版本不匹配或目录已用过，请分配新版本")
    # 每份回执只对应一次运行，不在失败目录中续写或覆盖历史结果。
    with (root / "started").open("xb"):
        pass
    receipt = {"id": root.name, "exit": -1, "files": []}
    try:
        yield output
        files = _files(output, include)
        receipt.update(exit=0, files=files)
        if len(json.dumps(receipt, ensure_ascii=False).encode("utf8")) > MAX_RECEIPT:
            receipt.update(exit=-1, files=[])
            raise ValueError("结果清单过大，请按数据划分分组")
    except subprocess.CalledProcessError as exc:
        receipt.update(exit=exc.returncode or -1, files=[])
        raise
    finally:
        temp = root / "completed.tmp"
        with temp.open("x", encoding="utf8") as fp:
            json.dump(receipt, fp, ensure_ascii=False)
            fp.flush()
            os.fsync(fp.fileno())
        temp.replace(root / "completed.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="研序分配的本版 output 目录")
    parser.add_argument(
        "--include", action="append", help="可重复，只登记匹配的相对路径，如 pred/*.ply"
    )
    parser.add_argument(
        "command", nargs=argparse.REMAINDER, help="-- 模型命令，{output} 表示专用目录"
    )
    args = parser.parse_args()
    if len(args.command) < 2 or args.command[0] != "--":
        parser.error("请在 -- 之后给出原模型命令")
    try:
        with reconstruction_output(args.output, include=args.include) as output:
            cmd = [arg.replace("{output}", str(output)) for arg in args.command[1:]]
            subprocess.run(cmd, env={**os.environ, "YANXU_OUTPUT_DIR": str(output)}, check=True)
    except subprocess.CalledProcessError as exc:
        print("重建进程失败，旧结果保留。", file=sys.stderr)
        return exc.returncode
    except (ValueError, OSError, KeyError) as exc:
        print(f"未登记成功，旧结果保留。{exc}", file=sys.stderr)
        return 1
    print("已生成本版清单。请在研序查看核验状态，在 T3 核对后再确认可用。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
