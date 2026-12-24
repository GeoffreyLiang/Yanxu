"""Build isolated Windows scientific runtimes from local installations. No pip or profile changes."""

import argparse
import json
import os
import shutil
from pathlib import Path


def optional(root, packages, names):
    dst = root / "Lib/site-packages"
    for src in packages.iterdir():
        if not any(
            src.name in (name, name + ".py", name + ".libs")
            or src.name.startswith(name + "-")
            and src.name.endswith(".dist-info")
            for name in names
        ):
            continue
        target = dst / src.name
        if target.exists():
            continue
        if src.is_file():
            shutil.copyfile(src, target)
        else:
            shutil.copytree(
                src,
                target,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pth"),
                copy_function=shutil.copyfile,
            )


def build(root, base, packages):
    root, base, packages = map(Path, (root, base, packages))
    if root.exists() and (root / "yanxu-runtime.json").is_file():
        return
    if (
        root.exists()
        or not (base / "python.exe").is_file()
        or not (packages / "numpy").is_dir()
    ):
        raise RuntimeError("Choose an empty target and a complete Windows runtime")
    root.mkdir(parents=True)

    def ignore(path, names):
        skip = {
            "__pycache__",
            ".git",
            ".cache",
            "node_modules",
            "Scripts",
            "site-packages",
        }
        return [
            x
            for x in names
            if x in skip
            or x.startswith(("__editable__", "tlsseg-", "~"))
            or x.endswith((".pth", ".pyc", ".pyo"))
        ]

    for name in ("python.exe", "pythonw.exe"):
        if (base / name).exists():
            shutil.copyfile(base / name, root / name)
    for dll in base.glob("*.dll"):
        shutil.copyfile(dll, root / dll.name)
    for item in ("Lib", "DLLs"):
        shutil.copytree(
            base / item, root / item, ignore=ignore, copy_function=shutil.copyfile
        )
    for item in ("Library/bin",):
        dest = root / item
        dest.mkdir(parents=True)
        for dll in (base / item).glob("*.dll"):
            if dll.name.lower().startswith(
                (
                    "libssl",
                    "libcrypto",
                    "zlib",
                    "zstd",
                    "libffi",
                    "ffi",
                    "sqlite3",
                    "libbz2",
                    "liblzma",
                    "libexpat",
                    "libiomp",
                    "libiconv",
                    "libwinpthread",
                    "mkl_",
                    "libopenblas",
                    "tbb",
                    "vcruntime",
                    "msvcp",
                )
            ):
                shutil.copyfile(dll, dest / dll.name)
    shutil.copytree(
        packages,
        root / "Lib/site-packages",
        ignore=ignore,
        copy_function=shutil.copyfile,
    )
    (root / "yanxu-runtime.json").write_text(
        json.dumps(
            {"base": str(base), "packages": str(packages), "format": 1},
            ensure_ascii=False,
        ),
        encoding="utf8",
    )
    print("ready", root, flush=True)


if __name__ == "__main__":
    assert os.name == "nt"
    parser = argparse.ArgumentParser()
    parser.add_argument("target", type=Path)
    parser.add_argument("--cpu", type=Path, required=True)
    parser.add_argument("--gpu", type=Path, required=True)
    parser.add_argument("--base", type=Path, required=True)
    args = parser.parse_args()
    build(args.target / "cpu", args.cpu, args.cpu / "Lib/site-packages")
    build(args.target / "gpu", args.base, args.gpu / "Lib/site-packages")
    optional(
        args.target / "gpu", args.base / "Lib/site-packages", ("scipy", "threadpoolctl")
    )
