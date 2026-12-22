"""演示项目只建候选、提案和计划。不会代签决定或启动实验。"""

from .rules import require

SAMPLES = [
    (
        "边缘保留的曲率优化",
        "几何处理",
        "减小几何噪声并保留台阶边界。",
        "优先考虑曲率，可另找方法。",
        "curve",
        "edge",
    ),
    (
        "孤立尖峰校正",
        "几何处理",
        "检测并抑制偏离邻域的几何尖峰。",
        "检查纹理边缘是否误判。",
        "spike",
    ),
    ("纹理邻域去噪", "纹理处理", "平滑同一色块中的通道噪声。", "避免跨越亮度跃变。", "chroma"),
    ("通道偏差校正", "纹理处理", "校正颜色的系统偏差。", "按通道观察误差变化。", "balance"),
    (
        "深度引导颜色平滑",
        "几何与纹理",
        "用高程变化控制颜色平滑权重。",
        "注意台阶周围的过平滑。",
        "joint",
    ),
]


def fixture_round(v, name="曲率权重对照", strengths=None):
    values = strengths or [1.0, 0.6]
    return dict(
        variant=v["id"],
        revision=v["revision"],
        commit=v["commit"],
        command=["main.py"],
        dataset="sample.json",
        space={"strength": values},
        seed=42,
        seed_flag="--seed",
        timeout=5,
        max_count=len(values),
        seconds_budget=5 * len(values),
        retries=0,
        device="cpu",
        method="在冻结的合成点上比较处理强度",
        protocol="z_mae 与 rgb_mae，均越低越好",
        split="15 点固定样例，全部评价，无训练集",
        environment="Python 3.10+ 标准库",
        weights="none",
        stop_rule="完成所有候选或达到累计时长上限即停止",
        name=name,
    )


def prepare(hub, c, a):
    c.require_human()
    require(
        a.get("confirmed") is True and a.get("source") == "@fixture", "仅在明确选择合成样例后使用"
    )
    p = hub.project_create(
        c,
        dict(
            name=a.get("name") or "点云几何与纹理联合优化",
            goal="比较局部几何与颜色处理在固定点集上的独立作用",
            source="@fixture",
            skip=True,
            confirmed=True,
            signature=a["signature"],
            paper="隔离演示 · 合成数据说明，无真实论文",
        ),
    )
    from .sample import NAMES

    variants = []
    for name, direction, goal, hint, *mods in SAMPLES:
        idea = hub.idea_propose(
            c,
            dict(
                name=name,
                goal=goal,
                direction=direction,
                paragraphs=[goal, hint],
                guidance=hint,
                constraints="禁止改动评价样本与真值。",
                acceptance="逐项关闭核验贡献，报告两种 MAE。",
            ),
        )
        for mod in mods:
            v = hub.variant_create(c, dict(idea=idea["id"], revision=1, name=NAMES[mod]))
            v = hub.variant_save(
                c,
                dict(
                    id=v["id"],
                    revision=1,
                    reason="创建隔离样例实现 · " + NAMES[mod],
                    fixture_module=mod,
                ),
            )
        variants.append(v)
    failure = c.create(
        "evidence",
        dict(
            idea=variants[1]["idea"],
            status="synthetic",
            protocol="固定合成 15 点，强度 1，逐项关闭，对比变化行数",
            first={"order": ["edge", "spike"], "z_mae": 0.0616667, "spike_effect": 0},
            revised={"order": ["spike", "edge"], "z_mae": 0.0356667, "spike_effect": 3},
            source="tests/test_lab.py · T08_order，固定样例回归，非本项目新运行",
        ),
    )
    event = c.event("demo.evidence", failure["id"], source=failure["source"])
    c.summarize(
        variants[1]["idea"],
        "合成样本的既有回归记录：先平滑再去尖峰时，移除去尖峰模块影响 0 行。反向顺序影响 3 行。",
        "failure",
        event,
        sources=[failure["id"]],
    )
    parents = [dict(variant=v["id"], idea=v["idea"], commit=v["commit"]) for v in variants[:2]]
    hub.idea_propose(
        c,
        dict(
            name="结构边缘与异常点联合处理",
            goal="检验边界保持与异常校正的互补性",
            direction="几何处理",
            paragraphs=["分别评估父项的代码与失败经验，再决定继承范围。"],
            parents=parents,
        ),
    )
    hub.round_propose(c, fixture_round(variants[0]))
    for title, ix in [
        ("A · 几何与纹理", [0, 2]),
        ("B · 尖峰与色偏", [1, 3]),
        ("C · 深度引导平滑", [4]),
    ]:
        items = [
            {
                "variant": variants[i]["id"],
                "idea": variants[i]["idea"],
                "commit": variants[i]["commit"],
                "files": ["main.py", variants[i]["module"] + ".py"],
            }
            for i in ix
        ]
        hub.work_plan(
            c, dict(name=title, goal="验证选中模块独立贡献，并从干净目录复跑。", items=items)
        )
    c.event("demo.prepared", p["id"], ideas=6, variants=6, plans=3)
    return p
