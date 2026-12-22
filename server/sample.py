"""隔离验收数据的专用适配器，不改写用户项目。"""

ORDER = ["spike", "curve", "edge", "chroma", "balance", "joint"]
NAMES = {
    "spike": "尖峰校正",
    "curve": "离散曲率",
    "edge": "边缘保留曲率",
    "chroma": "纹理去噪",
    "balance": "色偏校正",
    "joint": "几何引导平滑",
}


def compose(source, modules):
    lines = []
    for name in modules:
        if name not in ORDER:
            raise ValueError("未知样例模块")
        lines += [
            "if skip != " + repr(name) + ":",
            "    points = " + name + ".apply(points, strength)",
            "    trace.append(" + repr(name) + ")",
        ]
    return source.replace("# SELECTED IMPORTS", "\n".join("import " + m for m in modules)).replace(
        "# SELECTED CALLS", "\n    ".join(lines)
    )


def fixture_change(original, name, source):
    return {"main.py": compose(original, [name]), name + ".py": source}


def independent_expected(rows, modules):
    """独立计算期望，不使用所选实现的源代码或运行输出。"""
    pts = [{k: v for k, v in r.items() if k != "truth"} for r in rows]
    for name in modules:
        prev = pts
        pts = [p.copy() for p in prev]
        for i, p in enumerate(pts):
            if name == "balance":
                p["rgb"] = [round(min(255, c + 1), 6) for c in p["rgb"]]
            if not i:
                continue
            a, b = prev[i - 1 : i + 1]
            if name == "joint":
                w = 0.15 / (1 + 25 * (b["z"] - a["z"]) ** 2)
                p["rgb"] = [round(y * (1 - w) + x * w, 6) for x, y in zip(a["rgb"], b["rgb"])]
            if i >= len(pts) - 1:
                continue
            c = prev[i + 1]
            if name == "spike" and b["z"] > max(a["z"], c["z"]) + 0.3:
                p["z"] = round((a["z"] + c["z"]) / 2, 6)
            if name == "curve":
                p["z"] = round((a["z"] + c["z"]) * 0.2 + 0.6 * b["z"], 6)
            if abs(a["rgb"][0] - c["rgb"][0]) > 60:
                continue
            if name == "edge":
                p["z"] = round((a["z"] + 2 * b["z"] + c["z"] - 0.08) / 4, 6)
            if name == "chroma":
                p["rgb"] = [
                    round((u + v * 2 + w) / 4, 6) for u, v, w in zip(a["rgb"], b["rgb"], c["rgb"])
                ]
    z = sum(abs(r["z"] - s["truth"][0]) for r, s in zip(pts, rows)) / len(rows)
    rgb = sum(abs(u - v) for r, s in zip(pts, rows) for u, v in zip(r["rgb"], s["truth"][1])) / (
        3 * len(rows)
    )
    return {
        "points": pts,
        "modules": modules,
        "metrics": {"points": len(pts), "z_mae": round(z, 7), "rgb_mae": round(rgb, 7)},
    }


def verified_sample(repo, resources, job):
    """无人值守演练限定为发布包内已知实现，不接受扩展命令或用户自编代码。"""
    if (
        job.get("device") != "cpu"
        or job["command"][0] != "main.py"
        or set(job["config"]) != {"strength"}
    ):
        return False
    if job["command"] != [
        "main.py",
        "--strength",
        str(job["config"]["strength"]),
        "--seed",
        str(job["seed"]),
    ]:
        return False
    if (
        type(job["config"]["strength"]) not in (int, float)
        or not 0 <= job["config"]["strength"] <= 2
    ):
        return False
    files = set(repo.paths(job["commit"]))
    if not {"main.py", "sample.json"} <= files:
        return False
    root = resources / "fixtures"
    if repo.read(job["commit"], "sample.json") != (root / "original/sample.json").read_bytes():
        return False
    names = [key for key in ORDER if key + ".py" in files]
    if files != {"main.py", "sample.json"} | {n + ".py" for n in names}:
        return False
    if any(
        repo.read(job["commit"], k + ".py") != (root / "modules" / (k + ".py")).read_bytes()
        for k in names
    ):
        return False
    src = (root / "original/main.py").read_text(encoding="utf8")
    return repo.read(job["commit"], "main.py").decode() == (compose(src, names) if names else src)
