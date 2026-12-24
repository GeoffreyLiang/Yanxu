"""逐文件集成与独立交付。"""

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .gitstore import git, sha
from .ideas import field
from .rules import Problem, fingerprint, require, serial
from .safety import digest_file, relative_file, scrub
from .sample import ORDER, compose, independent_expected
from .storage import now
from .worker import sandbox

SPECIAL = {
    "verify.py",
    "work.lock.json",
    "expected.json",
    "receipt.json",
    "RUN.md",
    "DEPENDENCIES.lock",
    "MERGE.json",
}


def python_args(args):
    require(
        isinstance(args, list)
        and 0 < len(args) <= 64
        and all(isinstance(x, str) and len(x) < 500 and "\x00" not in x for x in args),
        "需要 Python 脚本与参数数组",
    )
    require(relative_file(args[0]).endswith(".py"), "首项应为项目内 .py 文件")
    require(
        not any(
            x.startswith("/") or ":\\" in x or "://" in x or "../" in x or "..\\" in x for x in args
        ),
        "命令只能使用项目内相对路径",
    )
    return args


def compose_plan(repo, base, items, fixture):
    data, owners, specs = {}, {}, {}
    conflicts = []
    names = [x["name"] for x in items]
    require(len(names) == len(set(names)), "不允许同名模块")
    for item in items:
        missing = [n for n in item.get("requires", []) if n not in names]
        if missing:
            conflicts.append(
                item["name"]
                + " 缺少依赖 "
                + ", ".join(missing)
                + "。请选择必要依赖、改写接口或移除该项。"
            )
        for family in ("interfaces", "config", "environment", "weights"):
            for key, value in item.get(family, {}).items():
                pair = family + " / " + key
                if pair in specs and specs[pair] != value:
                    conflicts.append(pair + " 声明冲突，请核对兼容性")
                specs[pair] = value
        paths = repo.paths(item["commit"])
        for name in item["files"]:
            require(name not in SPECIAL, "选中文件与交付元数据冲突")
            body = repo.read(item["commit"], name).decode("utf8") if name in paths else None
            if name in data and data[name] != body:
                if fixture and name == "main.py":
                    continue
                conflicts.append(name + " 被 " + owners[name] + " 和 " + item["name"] + " 同时修改")
            else:
                data[name] = body
                owners[name] = item["name"]
    actual = set(repo.paths(base))
    for name, body in data.items():
        if body is None:
            actual.discard(name)
        else:
            actual.add(name)
    for name, body in data.items():
        if not name.endswith(".py") or body is None:
            continue
        try:
            tree = ast.parse(body, filename=name)
        except SyntaxError as exc:
            conflicts.append(name + " 第 " + str(exc.lineno) + " 行语法异常")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                imports = [node.module] if node.module else []
            else:
                continue
            for mod in imports:
                top = mod.split(".")[0]
                if top in sys.stdlib_module_names or top in sys.builtin_module_names:
                    continue
                key = top + ".py"
                dirs = {"", str(Path(name).parent) + "/"}
                if any(
                    prefix + key in actual or any(f.startswith(prefix + top + "/") for f in actual)
                    for prefix in dirs
                ):
                    continue
                conflicts.append(
                    name
                    + " 依赖 "
                    + top
                    + "，未在所选来源或标准库找到。请只迁入必要依赖、改写接口或放弃此模块。"
                )
    seen = []
    remaining = items[:]
    while remaining:
        ready = [x for x in remaining if set(x.get("requires", [])) <= set(seen)]
        if not ready:
            if not conflicts:
                conflicts.append("模块依赖形成循环")
            break
        for item in ready:
            seen.append(item["name"])
            remaining.remove(item)
    if fixture:
        seen = [n for n in ORDER if n in names]
        if "edge" in names and "curve" in names:
            conflicts.append("曲率方案互斥，请仅选择一种")
        require(set(seen) == set(names), "样例模块未知")
        data["main.py"] = compose(repo.read(base, "main.py").decode(), seen)
    return data, conflicts, seen


def standalone_check(path,runtime=None):
    started = time.monotonic()
    try:
        if os.name=="nt":
            from .win_host import classic_verify
            done=classic_verify(path,runtime)
        else:
            cmd = sandbox(path, ["verify.py"], 18)
            cmd.insert(-1, "-I")
            done = subprocess.run(
                cmd,
                timeout=24,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
                cwd=path,
            )
    except subprocess.TimeoutExpired:
        return {"status": "failed", "reason": "核验超时", "exit": None}
    elapsed = round(time.monotonic() - started, 4)
    if done.returncode:
        return {
            "status": "failed",
            "exit": done.returncode,
            "seconds": elapsed,
            "reason": scrub(done.stderr.decode("utf8", "replace")[-900:]),
        }
    try:
        result = json.loads(done.stdout)
    except (ValueError, TypeError):
        return {"status": "failed", "exit": 0, "reason": "回执不是有效 JSON"}
    return {**result, "exit": done.returncode, "seconds": elapsed, "verified_at": now()}


class Works:
    def _chosen(self, c, inputs, fixture):
        require(isinstance(inputs, list) and 0 < len(inputs) <= 30, "请选择 1 到 30 个组成项")
        p = c.project()
        repo = c.repo
        out = []
        for row in inputs:
            v = c.get(row["variant"], "variant")
            require(v["idea"] == row["idea"], "方案与来源不匹配", "SCOPE_DENIED")
            commit = sha(row["commit"])
            require(
                commit
                in [v["commit"], v["base"]]
                + [x["commit"] for x in c.items("checkpoint", variant=v["id"]) if x.get("commit")],
                "版本不属于所选方案",
                "SCOPE_DENIED",
            )
            require(
                git(repo.repo, "merge-base", p["base"], commit) == p["base"], "缺少项目共同起点"
            )
            all_files = repo.changed(p["base"], commit)
            names = row.get("files") or []
            require(
                isinstance(names, list)
                and names
                and len(set(names)) == len(names)
                and set(names) <= set(all_files),
                "文件范围必须来自该提交差异",
                "SCOPE_DENIED",
            )
            item = {
                "idea": v["idea"],
                "variant": v["id"],
                "commit": commit,
                "files": names,
                "excluded": [n for n in all_files if n not in names],
                "note": field(row, "note", 800, True),
            }
            item["removed"] = [f for f in names if f not in repo.paths(commit)]
            if fixture:
                m = row.get("name") or v.get("module")
                require(
                    m in ORDER and sorted(names) == sorted([m + ".py", "main.py"]),
                    "示例需要选择模块和入口。其他文件请用自定义契约。",
                )
                item.update(
                    name=m, unit=["unit.py", m], ablation=["main.py", "--skip", m], requires=[]
                )
            else:
                item.update(
                    name=field(row, "name", 80),
                    requires=row.get("requires", []),
                    unit=python_args(row["unit"]),
                    ablation=python_args(row["ablation"]),
                )
                require(
                    isinstance(item["requires"], list)
                    and all(isinstance(x, str) for x in item["requires"]),
                    "依赖应为模块名称列表",
                )
                for key in ("interfaces", "config", "environment", "weights"):
                    require(isinstance(row.get(key, {}), dict), "接口、配置、环境、权重需按键登记")
                    item[key] = row.get(key, {})
            out.append(item)
        return out

    def work_plan(self, c, a):
        c.require_human()
        p = c.project()
        fixture = bool(p["fixture"] and not a.get("custom"))
        items = self._chosen(c, a["items"], fixture)
        _, conflicts, order = compose_plan(c.repo, p["base"], items, fixture)
        command = ["main.py"] if fixture else python_args(a["command"])
        expected = (
            independent_expected(json.loads(c.repo.read(p["base"], "sample.json")), order)
            if fixture
            else a.get("expected")
        )
        require(
            isinstance(expected, dict) and expected and len(serial(expected)) < 512000,
            "需提交可核对的期望输出，包含 metrics、modules 和 points 或 result",
        )
        contract = dict(
            base=p["base"],
            items=items,
            order=order,
            fixture=fixture,
            command=command,
            expected=expected,
            dependencies="Python >=3.10，标准库" if fixture else field(a, "dependencies", 1500),
            data="sample.json · 合成 15 点" if fixture else field(a, "data", 1500),
        )
        o = c.create(
            "work",
            dict(
                name=field(a, "name", 120),
                goal=field(a, "goal", 2000),
                plan=contract,
                signature=fingerprint(contract),
                status="conflict" if conflicts else "planned",
                conflicts=conflicts,
            ),
        )
        c.event(
            "work.planned",
            o["id"],
            order=order,
            conflicts=conflicts,
            sources=[x["commit"] for x in items],
        )
        if conflicts:
            self._decision(
                c,
                "question",
                o["id"],
                "集成取舍 · " + o["name"],
                {
                    "context": "\n".join(conflicts),
                    "options": "只迁入必要依赖、改写接口或放弃有关模块",
                    "recommendation": "检查来源与契约，另存新组合。回答不会自动扩大集成范围。",
                },
            )
        return o

    def merge_parents(self, c, v, sources, start):
        repo = c.repo
        orig = c.project()["base"]
        before = c.checkpoint(
            "pre_merge",
            start,
            variant=v["id"],
            inputs=[s["commit"] for s in sources],
            status="frozen",
            selection="approved_code",
        )
        item_list = [
            dict(name=x["variant"], commit=x["commit"], files=repo.changed(orig, x["commit"]))
            for x in sources
        ]
        changes, conflicts, _ = compose_plan(repo, orig, item_list, False)
        if conflicts:
            c.checkpoint(
                "post_merge",
                start,
                variant=v["id"],
                status="conflict",
                conflicts=conflicts,
                before=before["id"],
            )
            c.update(v, status="conflict", conflicts=conflicts)
            self._decision(
                c,
                "question",
                v["id"],
                "多父代码冲突",
                dict(
                    context="\n".join(conflicts),
                    options="人工适配或重选来源",
                    recommendation="先保留主起点，在单独方案中适配",
                ),
                v["idea"],
            )
            return
        usable = {k: t for k, t in changes.items() if t is not None or k in repo.paths(start)}
        if usable:
            repo.write(v["id"], usable, start)
        head, _ = repo.commit(v["id"], "Approved parents", start)
        c.checkpoint("post_merge", head, variant=v["id"], status="unverified", before=before["id"])
        c.update(v, commit=head)

    def _package(self, c, w, commit, path):
        plan = w["plan"]
        repo = c.repo
        repo.export(commit, path)
        require(not any((path / name).exists() for name in SPECIAL), "交付元数据与项目文件同名")
        shutil.copyfile(self.resources / "fixtures/verify.py", path / "verify.py")
        if plan["fixture"]:
            shutil.copyfile(self.resources / "fixtures/unit.py", path / "unit.py")
        ordered = [next(x for x in plan["items"] if x["name"] == m) for m in plan["order"]]
        (path / "expected.json").write_text(serial(plan["expected"]) + "\n", encoding="utf8")
        (path / "DEPENDENCIES.lock").write_text(
            plan["dependencies"] + "\n" + plan["data"] + "\n", encoding="utf8"
        )
        (path / "MERGE.json").write_text(
            serial(
                {
                    "items": ordered,
                    "order": plan["order"],
                    "base": plan["base"],
                    "resolution": "按明确选项重写样例入口"
                    if plan["fixture"]
                    else "逐文件选择，冲突中止",
                }
            ),
            encoding="utf8",
        )
        (path / "RUN.md").write_text(
            "# "
            + w["name"]
            + "\n\n"
            + w["goal"]
            + "\n\n"
            + plan["dependencies"]
            + "\n\n"
            + plan["data"]
            + "\n\n在当前目录执行 python3 -B verify.py。Windows 也可使用 python -B verify.py。"
            "\n\n入口参数见 work.lock.json 的 command。预期结果见 expected.json，交付核验见 receipt.json。"
            "\n\n只有在数据与依赖就绪、确认来源可信后才运行。运行成功只说明通过本次样本验证。\n",
            encoding="utf8",
        )
        lock = {
            "commit": commit,
            "base": plan["base"],
            "work": w["id"],
            "selected": ordered,
            "command": plan["command"],
            "sha256": {
                p.relative_to(path).as_posix(): digest_file(p)
                for p in path.rglob("*")
                if p.is_file()
            },
        }
        (path / "work.lock.json").write_text(
            json.dumps(lock, ensure_ascii=False, indent=2), encoding="utf8"
        )

    def work_integrate(self, c, a):
        c.require_human()
        work = c.get(a["id"], "work", a["revision"])
        plan = work["plan"]
        require(work["status"] == "planned", "请先解决冲突或另存组合", "CONFLICT")
        require(
            a.get("signature") == work["signature"] == fingerprint(plan),
            "选项已变更",
            "STALE_REVISION",
        )
        require(a.get("verify") is True, "需明确许可本地 CPU 最小验证", "NEEDS_APPROVAL")
        project = c.project()
        require(not project["paused"] and not project["stopped"], "项目已暂停派发")
        c.store.space(8388608 + 4 * (project.get("manifest") or {}).get("size", 0))
        repo = c.repo
        changes, conflicts, order = compose_plan(repo, plan["base"], plan["items"], plan["fixture"])
        require(not conflicts and order == plan["order"], "集成条件已变更", "STALE_REVISION")
        before = c.checkpoint(
            "pre_merge",
            plan["base"],
            work=work["id"],
            inputs=plan["items"],
            order=order,
            status="frozen",
        )
        ref = work["id"]
        try:
            repo.checkout(ref, plan["base"])
            repo.write(ref, changes, plan["base"])
            head, files = repo.commit(ref, "Integrate " + ref, plan["base"])
            c.checkpoint(
                "post_merge",
                head,
                work=ref,
                before=before["id"],
                status="pending_verification",
                manifest=files,
                resolution="选中模块按顺序适配入口" if plan["fixture"] else "逐文件应用",
            )
        except (Problem, OSError, ValueError) as ex:
            c.checkpoint(
                "post_merge",
                None,
                work=ref,
                before=before["id"],
                status="conflict",
                error=type(ex).__name__,
            )
            return c.update(work, status="conflict", conflicts=["未能集成，保留现场供检查"])
        path = repo.root / "works" / ref
        try:
            self._package(c, work, head, path)
            package_hash = digest_file(path / "work.lock.json")
            with tempfile.TemporaryDirectory(dir=repo.root / "runs") as scratch:
                clean = Path(scratch) / "fresh"
                shutil.copytree(path, clean)
                receipt = standalone_check(clean,self.cpu_runtime)
            repo.verify_original(project.get("manifest"))
            require(
                receipt.get("status") != "runnable" or receipt.get("commit") == head,
                "验证版本不匹配",
            )
        except (Problem, OSError, ValueError, KeyError) as ex:
            receipt = {"status": "failed", "reason": scrub(str(ex))}
        if path.exists():
            (path / "receipt.json").write_text(
                json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf8"
            )
        c.event("work.verified", ref, commit=head, receipt=receipt)
        c.checkpoint("finish", head, work=ref, status=receipt["status"], receipt=receipt)
        return c.update(
            work,
            commit=head,
            status=receipt["status"],
            receipt=receipt,
            package_hash=locals().get("package_hash"),
            path="projects/" + c.pid + "/works/" + ref,
        )
