"""系统标识生成路径。所有 Git 引用写入在研究服务锁内串行完成。"""

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .rules import Problem, require
from .safety import contained, preview, read_regular, reason, relative_file

GENERATED_FOLDERS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "node_modules"}
GIT = (shutil.which("git.exe") or "git.exe") if os.name=="nt" else "/usr/bin/git"


def git_environment():
    if os.name!="nt":
        return {}
    return {**{k:os.environ[k] for k in ("SystemRoot","WINDIR","TEMP","TMP","COMSPEC") if k in os.environ},
            "GIT_CONFIG_GLOBAL":"NUL","PATH":os.pathsep.join([str(Path(GIT).parent),os.environ["SystemRoot"]+"\\System32"])}


def ident(value):
    require(
        isinstance(value, str) and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,62}", value), "对象编号无效"
    )
    return value


def sha(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value), "请使用完整提交编号")
    return value


def git(cwd, *args, raw=False, allow=()):
    p = subprocess.run(
        [
            GIT,
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.autocrlf=false",
            "-c",
            "protocol.file.allow=never",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.protectNTFS=true",
            "-c",
            "core.quotePath=false",
            "-c",
            "user.name=Research Hub",
            "-c",
            "user.email=local@research.invalid",
            *args,
        ],
        cwd=cwd,
        capture_output=True,
        timeout=35,
        env={
            "HOME": "/nonexistent",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_TERMINAL_PROMPT": "0",
            "PATH": "/usr/bin:/bin",
            "LANG": "C.UTF-8",
            **git_environment(),
        },
    )
    if p.returncode and p.returncode not in allow:
        raise Problem(
            "GIT_ERROR",
            "Git 操作未完成，现场已保留，请核对工作区与磁盘空间",
            operation=args[0],
            exit=p.returncode,
        )
    return p.stdout if raw else p.stdout.decode("utf8").strip()


def scan_source(folder, allowed_root, limit):
    root = Path(folder).resolve(strict=True)
    require(
        root.is_relative_to(Path(allowed_root).resolve(strict=True))
        and root != Path(allowed_root).resolve(),
        "源目录必须位于授权导入目录下",
        "SCOPE_DENIED",
    )
    manifest = preview(root, limit)
    manifest["git"] = "无 Git 元数据"
    manifest["dirty"] = []
    if (root / ".git").is_dir() and not (root / ".git").is_symlink():
        try:
            # 从本地索引只读列出跟踪项，不执行原仓库中的命令、钩子或过滤器。
            clean_env = {
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_OPTIONAL_LOCKS": "0",
                "PATH": "/usr/bin",
                **git_environment(),
            }
            result = subprocess.run(
                [
                    GIT,
                    "-c",
                    "core.fsmonitor=false",
                    "-c",
                    "core.hooksPath=/dev/null",
                    "ls-files",
                    "-s",
                    "-z",
                ],
                cwd=root,
                env=clean_env,
                capture_output=True,
                timeout=12,
                check=True,
            )
            index = {}
            for row in result.stdout.split(b"\0"):
                if not row:
                    continue
                attr, path = row.split(b"\t", 1)
                index[path.decode()] = attr.decode().split()[1]
            for f in manifest["files"]:
                data = read_regular(contained(root, f["path"]))
                oid = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
                if oid != index.get(f["path"]):
                    manifest["dirty"].append(f["path"])
            head = git(root, "rev-parse", "--verify", "HEAD")
            staged = git(
                root,
                "diff-index",
                "--cached",
                "--no-ext-diff",
                "--no-textconv",
                "--name-only",
                "-z",
                head,
                raw=True,
            )
            manifest["dirty"] = sorted(
                set(manifest["dirty"]) | {p.decode() for p in staged.split(b"\0") if p}
            )
            manifest["git"] = "已比较工作区、索引与 HEAD"
        except Exception:
            manifest["git"] = "原来源版本未能核实，确认前请手动核对"
    elif (root / ".git").exists():
        manifest["git"] = "外部 Git 元数据未读取"
    require(manifest["files"], "没有可导入的源码")
    return manifest


def copy_manifest(src, dest, manifest):
    dest.mkdir(parents=True, exist_ok=False)
    for item in manifest["files"]:
        p = contained(src, item["path"])
        data = read_regular(p)
        require(
            hashlib.sha256(data).hexdigest() == item["sha256"],
            "预览后源文件发生变化",
            "STALE_REVISION",
        )
        target = contained(dest, item["path"], False)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as f:
            f.write(data)
        target.chmod(0o755 if item["executable"] else 0o644)


def freeze(path):
    for sub in path.rglob("*"):
        if sub.is_symlink():
            raise ValueError("不允许符号链接")
        sub.chmod(0o555 if sub.is_dir() or sub.stat().st_mode & 0o111 else 0o444)
    path.chmod(0o555)


class Repo:
    def __init__(self, root):
        self.root = Path(root)
        for item in ("repo", "trees", "original", "assets", "runs", "works"):
            require(not (self.root / item).is_symlink(), "项目子目录不能是外部链接", "SCOPE_DENIED")
        self.repo = self.root / "repo"
        self.original = self.root / "original"
        self.trees = self.root / "trees"

    def create(self):
        self.root.mkdir(parents=True, exist_ok=False)
        for key in ("trees", "runs", "assets", "works", "manifests"):
            (self.root / key).mkdir()
        git(self.root, "init", "--bare", "--initial-branch=origin", "--template=", "repo")

    def initial(self, src=None, manifest=None):
        require(
            not git(self.repo, "for-each-ref", "refs/heads") and not self.original.exists(),
            "项目已经有来源提交",
            "CONFLICT",
        )
        stage = self.root / "initial"
        if src:
            copy_manifest(src, self.original, manifest)
            freeze(self.original)
            copy_manifest(self.original, stage, manifest)
        else:
            stage.mkdir()
        git(self.repo, "--work-tree=" + str(stage), "add", "-f", "-A", "--", ".")
        git(
            self.repo,
            "--work-tree=" + str(stage),
            "commit",
            "--allow-empty",
            "-m",
            "O: source snapshot" if src else "Initial project without an original",
        )
        commit = git(self.repo, "rev-parse", "HEAD")
        shutil.rmtree(stage)
        if src:
            self.verify_original(manifest)
            actual = {
                n: hashlib.sha256(self.read(commit, n)).hexdigest() for n in self.paths(commit)
            }
            require(
                actual == {f["path"]: f["sha256"] for f in manifest["files"]},
                "Git 过滤器改变了初始快照，请检查 .gitattributes",
                "SOURCE_MISMATCH",
            )
        return commit

    def verify_original(self, manifest):
        if not manifest:
            return
        now = preview(self.original)
        if os.name=="nt":
            modes={v["path"]:v["executable"] for v in manifest["files"]}
            for item in now["files"]:
                item["executable"]=modes.get(item["path"],False)
        require(
            not now["excluded"] and now["files"] == manifest["files"],
            "只读原版完整性异常",
            "INTEGRITY_ERROR",
        )

    def tree(self, ref):
        return contained(self.trees, ident(ref), False)

    def checkout(self, ref, commit):
        target = self.tree(ref)
        require(not target.exists(), "工作区已存在，需先对账", "OUTCOME_UNKNOWN")
        git(self.repo, "worktree", "add", "-b", "w_" + ref, str(target), sha(commit))
        return target

    def inspect(self, ref, expected=None):
        path = self.tree(ref)
        require(path.is_dir(), "找不到工作区", "INTEGRITY_ERROR")
        ptr = read_regular(path / ".git", 4096).decode().strip()
        expected_ptr = "gitdir: " + str(self.repo / "worktrees" / ref)
        require(ptr == expected_ptr or (os.name=="nt" and ptr=="gitdir: "+(self.repo/"worktrees"/ref).as_posix()),
                "工作区指针与登记值不一致", "INTEGRITY_ERROR")
        head = git(path, "rev-parse", "HEAD")
        require(
            git(path, "symbolic-ref", "--short", "HEAD") == "w_" + ref,
            "工作区分支被更换",
            "INTEGRITY_ERROR",
        )
        if expected:
            require(head == expected, "分支已移动，需核对现场", "STALE_REVISION")
        return head

    def commit(self, ref, message, expected=None):
        head = self.inspect(ref, expected)
        path = self.tree(ref)
        scan = preview(path)
        ignored = [
            e["path"]
            for e in scan["excluded"]
            if Path(e["path"]).name in GENERATED_FOLDERS and e["reason"] == "版本库、缓存或环境目录"
        ]
        excluded = [e for e in scan["excluded"] if e["path"] != ".git" and e["path"] not in ignored]
        require(
            not excluded,
            "发现未纳入的文件或疑似凭据，提交已阻止",
            "UNSAFE_FILE",
            excluded=excluded[:20],
        )
        git(path, "add", "-A", "-f", "--", ".", *[":(exclude,literal)" + d for d in ignored])
        if git(path, "diff", "--cached", "--name-only", "--no-ext-diff"):
            git(path, "commit", "-m", message[:180])
            head = git(path, "rev-parse", "HEAD")
        require(
            set(self.paths(head)) == {f["path"] for f in scan["files"]},
            "源码清单出现遗漏",
            "INTEGRITY_ERROR",
        )
        return head, scan["files"]

    def paths(self, commit):
        rows = git(self.repo, "ls-tree", "-rz", sha(commit), raw=True).split(b"\0")
        result = {}
        for row in rows:
            if not row:
                continue
            attrs, p = row.split(b"\t", 1)
            mode, kind, oid = attrs.decode().split()
            require(
                kind == "blob" and mode in ("100644", "100755"),
                "存在未授权的子模块或外链",
                "UNSAFE_FILE",
            )
            result[relative_file(p.decode())] = (mode, oid)
        return result

    def read(self, commit, name):
        return git(self.repo, "cat-file", "blob", sha(commit) + ":" + relative_file(name), raw=True)

    def export(self, commit, dest):
        dest.mkdir(parents=True, exist_ok=False)
        for name, (mode, oid) in self.paths(commit).items():
            out = contained(dest, name, False)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(git(self.repo, "cat-file", "blob", oid, raw=True))
            out.chmod(0o755 if mode == "100755" else 0o644)

    def changed(self, base, commit):
        names = git(
            self.repo,
            "diff",
            "--name-only",
            "--no-renames",
            "-z",
            sha(base),
            sha(commit),
            "--",
            raw=True,
        )
        return [relative_file(n.decode()) for n in names.split(b"\0") if n]

    def write(self, ref, changes, expected):
        self.inspect(ref, expected)
        base = self.tree(ref)
        require(isinstance(changes, dict) and 0 < len(changes) <= 100, "每次可提交 1 至 100 个文件")
        # 明确文件更新不能覆盖研究者尚未登记的本地改动。忽略项中的配置也纳入比对。
        before = preview(base)
        tracked = self.paths(expected)
        uncommitted = set(tracked) != {f["path"] for f in before["files"]}
        if not uncommitted:
            for item in before["files"]:
                blob = read_regular(contained(base, item["path"]))
                oid = hashlib.sha1(b"blob " + str(len(blob)).encode() + b"\0" + blob).hexdigest()
                mode = "100755" if item["executable"] else "100644"
                if tracked[item["path"]][1]!=oid or (os.name!="nt" and tracked[item["path"]][0]!=mode):
                    uncommitted = True
                    break
        require(
            not uncommitted, "工作目录有尚未登记的改动，请先登记本地改动或使用独立副本", "CONFLICT"
        )
        require(
            all(
                x["path"] == ".git"
                or (
                    Path(x["path"]).name in GENERATED_FOLDERS
                    and x["reason"] == "版本库、缓存或环境目录"
                )
                for x in before["excluded"]
            ),
            "工作区含外链、私有文件或未核对的改动",
            "UNSAFE_FILE",
        )
        for name, value in changes.items():
            p = contained(base, name, False)
            if value is None:
                require(p.is_file() and p.stat().st_nlink == 1, "只能移除方案内已存在的普通文件")
            else:
                require(isinstance(value, str), "需要 UTF-8 源码")
                data = value.encode()
                why = reason(name, len(data), data)
                require(not why, why, "UNSAFE_FILE")
        for name, value in changes.items():
            p = contained(base, name, False)
            if value is None:
                p.unlink()
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
                    f.write(value.encode())
                    tmp = Path(f.name)
                tmp.chmod(0o755 if p.exists() and p.stat().st_mode & 0o111 else 0o644)
                tmp.replace(p)
