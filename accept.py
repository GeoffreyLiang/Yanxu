"""只操作显式的独立验收根；每次运行创建新的临时目录。"""

import argparse
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

from server import host, proof, storage
from server.rules import Problem, require

BASE = Path(__file__).resolve().parent


def remove_temp(path, parent):
    path = path.resolve(strict=True)
    require(
        path.parent == parent.resolve(strict=True) and path.name.startswith("yr-"),
        "临时目录边界错误",
    )

    def retry(fn, p, exc):
        os.chmod(Path(p).parent, 0o700)
        os.chmod(p, 0o700)
        fn(p)

    shutil.rmtree(path, onerror=retry)


class Receipt(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rows = []

    def startTest(self, test):
        self.begin = time.monotonic()
        super().startTest(test)

    def addSuccess(self, test):
        self.rows.append(
            {
                "test": test._testMethodName,
                "status": "local_ok",
                "seconds": round(time.monotonic() - self.begin, 3),
            }
        )
        super().addSuccess(test)

    def addError(self, test, err):
        self.rows.append({"test": test._testMethodName, "status": "error", "type": err[0].__name__})
        super().addError(test, err)

    def addFailure(self, test, err):
        self.rows.append(
            {"test": test._testMethodName, "status": "failed", "type": err[0].__name__}
        )
        super().addFailure(test, err)

    def addSkip(self, test, reason):
        self.rows.append({"test": test._testMethodName, "status": "skipped", "reason": reason})
        super().addSkip(test, reason)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["test", "demo", "evidence"])
    parser.add_argument("--test-root", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--budget-mib", required=True)
    parser.add_argument("--reserve-mib", type=int,default=2048)
    parser.add_argument("--delivery", type=Path, help="仅将本次合成演示交付到不存在的新目录")
    args = parser.parse_args()
    test = args.test_root.expanduser().resolve()
    live = args.root.expanduser().resolve()
    require(
        test.is_relative_to(Path.home()) and test != Path.home() and os.getuid() != 0,
        "测试区必须位于普通用户主目录内",
    )
    require(
        not test.is_relative_to(live)
        and not live.is_relative_to(test)
        and not test.is_relative_to(BASE)
        and not BASE.is_relative_to(test),
        "测试区必须独立",
    )
    marker = test / ".research-tests"
    if test.exists() and any(test.iterdir()):
        require(marker.is_file(), "不复用非本系统的目录")
    test.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not marker.is_file():
        marker.write_text("v1\n")
    from server.disk_policy import parse_limit,headroom
    available=headroom(live,test,parse_limit(args.budget_mib),args.reserve_mib<<20)
    require(available >= 96 * (1 << 20), "隔离回归需要至少 96 MiB 的可用预算")
    require(host.cpu_check(BASE / "fixtures/original"), "CPU 隔离检查不通过，不执行任何程序")
    target = args.delivery.expanduser().resolve() if args.delivery else None
    if target:
        require(not target.exists() and target.parent.is_dir(), "验收交付位置须为新目录")
    work = Path(tempfile.mkdtemp(prefix="yr-", dir=test))
    output = work / "evidence"
    result = {}
    try:
        if args.action in ("test", "evidence"):
            from tests import test_lab

            test_lab.TEST_ROOT = work
            suite = unittest.defaultTestLoader.loadTestsFromModule(test_lab)
            runner = unittest.TextTestRunner(verbosity=2, resultclass=Receipt).run(suite)
            result.update(
                tests=runner.rows,
                run=runner.testsRun,
                passed=runner.wasSuccessful() and not runner.skipped,
            )
            require(result["passed"], "隔离测试未全部通过")
        if args.action in ("demo", "evidence"):
            store = storage.Store(
                work / "synthetic",
                min(available, 256 << 20),
                (BASE / "migrations/001.sql").read_text(encoding="utf8"),
            )
            result["sample"] = proof.run_demo(store, BASE, output)
        if args.action in ("demo", "evidence") or target:
            if not target:
                target = test / (
                    "receipt-"
                    + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
                    + "-"
                    + storage.uid("e")[-4:]
                )
            output.mkdir(exist_ok=True)
            (output / "regression.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
            )
            shutil.copytree(output, target)
            print("本次合成回执　" + str(target))
        print(
            json.dumps(
                {"sample": result.get("sample"), "tests": result.get("run")}, ensure_ascii=False
            )
        )
    finally:
        remove_temp(work, test)


if __name__ == "__main__":
    try:
        main()
    except Problem as e:
        print(e.code + " · " + e.message, file=sys.stderr)
        sys.exit(1)
