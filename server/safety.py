"""导入清单和日志共用的保守边界。管理目录和原始位置仅在本机维护。"""

import hashlib
import os
import re
import stat
from pathlib import Path, PurePosixPath

secret_rx = re.compile(
    r"(?i)(?:-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|"
    r"(?:bearer\s+|ghp_|github_pat_|sk-(?:proj-)?|AKIA)[\w.+/=-]{10,}|"
    r"(?:password|secret|access[_-]?token|api[_-]?key|authorization|client_secret)"
    r'["\x27]?\s*[:=]\s*["\x27]?(?:bearer\s+|basic\s+)?[^\s,"\x27}]{1,}|'
    r"https?://[^/\s]{1,80}:[^/\s]{1,80}@[\w.-]+)"
)
private_url_rx = re.compile(r"(?i)\b(?:https?|s3|ssh|ftp)://[^\s]+")
location_rx = re.compile(
    r"(?i)(?:[a-z]:[\\/]|\\\\|/(?:mnt|home|root|media|var|tmp|opt)/)[^\n\r,;，；]*"
)
danger_names = {
    ".npmrc",
    ".pypirc",
    ".netrc",
    "credentials",
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
    "credentials.json",
    "secrets.json",
    "config.private",
    "auth.json",
    ".git-credentials",
}
skip_parts = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    ".DS_Store",
    ".idea",
    ".vscode",
    ".ssh",
    ".aws",
}
safe_exts = {
    ".py",
    ".md",
    ".txt",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
    ".ini",
    ".cfg",
    ".rst",
    ".csv",
    ".tsv",
    ".c",
    ".cc",
    ".cpp",
    ".h",
    ".hpp",
    ".cu",
    ".cuh",
    ".cl",
    ".pyi",
    ".lock",
    ".xml",
    ".sh",
    ".js",
    ".ts",
    ".tsx",
    ".css",
    ".html",
    ".rs",
    ".go",
    ".m",
    ".r",
    ".lua",
    ".tex",
    ".bib",
    ".gitignore",
    ".gitattributes",
    ".dockerignore",
    ".ipynb",
    ".jsonl",
    ".env.example",
}


def scrub(value):
    if isinstance(value, str):
        s = secret_rx.sub("[凭据已隐藏]", value)
        s = private_url_rx.sub("[链接已隐藏]", s)
        return location_rx.sub("[本机路径]", s)
    if isinstance(value, dict):
        return {
            k: scrub(v)
            for k, v in value.items()
            if k.lower()
            not in (
                "secret",
                "password",
                "token",
                "cookie",
                "auth",
                "access_token",
                "local_source",
                "raw_path",
                "lease",
            )
        }
    if isinstance(value, (list, tuple)):
        return [scrub(v) for v in value]
    return value


def relative_file(name):
    if not isinstance(name, str) or not name or len(name) > 320:
        raise ValueError("无效文件名")
    if (
        "\\" in name
        or ":" in name
        or re.search(r"[\x00-\x1f\x7f]", name)
        or any(
            p in ("", ".", "..")
            or p.casefold() == ".git"
            or (os.name=="nt" and os.path.isreserved(p))
            or p.endswith((".", " "))
            or len(p.encode()) > 220
            or p.startswith("-")
            for p in name.split("/")
        )
    ):
        raise ValueError("路径不可越过工作区或指向 Git 元数据")
    return PurePosixPath(name).as_posix()


def contained(root, name, must_exist=True):
    if Path(root).is_symlink():
        raise ValueError("工作根目录不能是外部链接")
    base = Path(root).resolve(strict=True)
    path = base / relative_file(name)
    here = base
    for part in path.relative_to(base).parts:
        here = here / part
        if here.is_symlink() or (os.name=="nt" and here.is_junction()):
            raise ValueError("不允许符号链接")
    result = path.resolve(strict=must_exist)
    if not result.is_relative_to(base) or result == base:
        raise ValueError("越界路径")
    return result


def reason(name, size, data=None):
    try:
        relative_file(name)
    except ValueError:
        return "非法路径"
    f = PurePosixPath(name)
    n = f.name.lower()
    if any(part in skip_parts for part in f.parts):
        return "版本库、缓存或环境目录"
    if n == ".gitmodules":
        return "子模块需独立确认"
    if (
        n.startswith(".env")
        or n in danger_names
        or n.endswith((".key", ".pfx", ".pem", ".p12", ".crt"))
        or re.match(r"(?:credentials?|secrets?|passwords?|private|.*\.local)\.", n)
    ):
        return "私有配置或凭据"
    if size > 2 * 1024 * 1024:
        return "超过 2 MiB，改用资产引用"
    if (
        f.suffix.lower() not in safe_exts
        and n not in safe_exts
        and n not in ("license", "readme", "makefile", "dockerfile", "notice", "authors", "version")
    ):
        return "未列入源码格式"
    if data is not None:
        if b"\0" in data:
            return "二进制内容"
        try:
            text = data.decode("utf8")
        except UnicodeDecodeError:
            return "非 UTF-8 文件"
        if secret_rx.search(text):
            return "疑似凭据"
        if text.startswith("version https://git-lfs.github.com/spec/"):
            return "未展开的 LFS 依赖"
    return ""


def digest_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_regular(path, limit=2 * 1024 * 1024):
    if os.name=="nt":
        from .win_files import regular
        fd=regular(path)
    else:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size > limit:
            raise ValueError("拒绝非普通文件、硬链接或超限文件")
        data = f.read(limit + 1)
        if len(data) != st.st_size:
            raise ValueError("文件在预览后发生变化")
    return data


def preview(root, size_limit=64 * 1024 * 1024):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("需要源码目录")
    files = []
    excluded = []
    size = 0
    visited = 0

    def fail(error):
        raise ValueError("存在不可读取目录，请检查权限")

    for folder, dirs, names in os.walk(root, topdown=True, onerror=fail, followlinks=False):
        base = Path(folder)
        dirs.sort()
        for item in dirs[:] + sorted(names):
            visited += 1
            if visited > 5000:
                raise ValueError("文件过多，请选取更小的源码范围")
            p = base / item
            rel = p.relative_to(root).as_posix()
            st = p.lstat()
            why = ""
            if stat.S_ISLNK(st.st_mode) or (os.name=="nt" and st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                why = "符号链接或外链"
            elif item in skip_parts:
                why = "版本库、缓存或环境目录"
            elif stat.S_ISDIR(st.st_mode):
                if (p / ".git").exists():
                    why = "嵌套仓库或子模块"
                else:
                    relative_file(rel)
                    continue
            elif not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
                why = "非普通文件或硬链接"
            else:
                why = reason(rel, st.st_size)
                if not why:
                    data = read_regular(contained(root, rel))
                    why = reason(rel, st.st_size, data)
            if why:
                if item in dirs:
                    dirs.remove(item)
                excluded.append({"path": rel, "reason": why})
            else:
                size += st.st_size
                if size > size_limit:
                    raise ValueError("导入超出可用容量限制")
                files.append(
                    {
                        "path": rel,
                        "size": st.st_size,
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "executable": bool(st.st_mode & 0o111),
                    }
                )
    return {"files": files, "excluded": excluded, "size": size}
