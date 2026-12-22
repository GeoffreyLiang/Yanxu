"""独立 Work 自检。按 manifest 中的选项执行，未核实来源的包不要直接运行。"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def verify():
    plan = json.loads((ROOT / "work.lock.json").read_text(encoding="utf8"))
    if sys.version_info < (3, 10):
        raise RuntimeError("需要 Python 3.10 或更高版本")

    def run(args):
        p = subprocess.run(
            [sys.executable, "-B", "-s", *args], cwd=ROOT, capture_output=True, timeout=15
        )
        if p.returncode:
            raise RuntimeError("检查失败 " + str(args[0]) + " " + str(p.returncode))
        return json.loads(p.stdout)

    tests = []
    for selected in plan["selected"]:
        for rel in selected["files"]:
            if rel not in selected.get("removed", []) and not (ROOT / rel).is_file():
                raise ValueError("缺失依赖 " + rel)
        if selected.get("unit"):
            if run(selected["unit"]).get("ok") is not True:
                raise ValueError("单测失败 " + selected["name"])
            tests.append(selected["name"])
    result = run(plan["command"])
    if not isinstance(result, dict) or not isinstance(result.get("metrics"), dict):
        raise ValueError("入口需要返回包含 metrics 的 JSON 对象")
    key = "points" if "points" in result else "result"
    if (
        not isinstance(result.get("modules"), list)
        or not isinstance(result.get(key), list)
        or not result[key]
    ):
        raise ValueError("需要输出 modules 和非空 points 或 result 数组以验证贡献")
    expected = json.loads((ROOT / "expected.json").read_text(encoding="utf8"))
    names = [s["name"] for s in plan["selected"]]
    missing = [n for n in names if n not in result["modules"]]
    if missing:
        raise ValueError("入口没有调用 " + ", ".join(missing))
    if len(names) != len(result["modules"]) or set(names) != set(result["modules"]):
        raise ValueError("模块调用重复或含未选择模块")
    if result != expected:
        raise ValueError("与冻结的期望输出不符")
    effects = {}
    for item in plan["selected"]:
        name = item["name"]
        alternative = run(item["ablation"])
        if name in alternative["modules"] or set(alternative["modules"]) != set(names) - {name}:
            raise ValueError("消融范围无效 " + name)
        if len(alternative[key]) != len(result[key]):
            raise ValueError("长度不符 " + name)
        changed = sum(a != b for a, b in zip(alternative[key], result[key]))
        if not changed:
            raise ValueError("移除后结果相同，独立贡献未通过 " + name)
        effects[name] = changed
    for rel, digest in plan.get("sha256", {}).items():
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest:
            raise ValueError("文件校验不匹配 " + rel)
    return {
        "status": "runnable",
        "commit": plan["commit"],
        "metrics": result["metrics"],
        "modules": names,
        "unit_tests": tests,
        "ablation_changed_rows": effects,
        "checks": ["依赖完整", "模块单测", "输入输出契约", "端到端对照", "逐项消融", "清单校验"],
    }


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, sort_keys=True))
