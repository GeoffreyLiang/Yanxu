"""将冻结的科研申请呈现给官方 T3 Workflows，解析其网页选择。"""

import datetime as dt
import re

from .meter import HOUR, hours_text
from .reviews import LABELS, ROUND_TYPES
from .rounds import configs, config_args
from .rules import fingerprint, require, serial
from .safety import scrub
from .sample import verified_sample

TAKES = {
    "idea": "目标",
    "theory": "理论",
    "code": "代码",
    "summary": "摘要",
    "weights": "权重",
    "environment": "环境",
    "experiment": "实验",
    "references": "引用",
    "failures": "失败经验",
}
APPROVE = "批准"
REJECT = "驳回"
SOME = "批准指定编号"
ALL = "批准全部"
RUN = "批准并运行全部"
RUN_SOME = "批准并运行指定编号"
REPLY = "提交答复"
CUSTOM = "选择继承内容"
GOALS = "只继承目标"
REVISE = "退回调整"
ACCEPT_OUTPUT = "确认本版可用"
REPLACE_OUTPUT = "确认可用并清理旧结果"
KEEP_OUTPUTS = "暂不采用，保留结果"


def option(value, description, reason=False):
    return {"value": value, "description": description, "requireReason": reason}


def describe_parents(parents):
    out = []
    for n, p in enumerate(parents, 1):
        take = [TAKES[key] for key, x in p["counts"].items() if x and key in TAKES]
        out.append(
            f"{n} · {p['name']}（{'、'.join(take)}）"
            + (" @" + p["commit"][:10] if p["commit"] else "")
        )
    return out


def format_question(c, d, hub):
    body = d["details"]
    kind = d["type"]
    options = []
    lines = []
    if kind in ROUND_TYPES:
        candidates = body.get("candidates") or configs(body)
        run = (
            body["device"] == "cpu"
            and hub.cpu_isolated
            and c.project()["fixture"]
            and body["seconds_budget"] <= 43200
            and all(
                set(cfg) == {"strength"}
                and type(cfg["strength"]) in (int, float)
                and 0 <= cfg["strength"] <= 2
                for cfg in candidates
            )
            and verified_sample(
                c.repo,
                hub.resources,
                {**body, "config": candidates[0], "command": config_args(body, candidates[0])},
            )
        )
        lines += [
            body["method"],
            f"版本 {body['commit'][:12]} · {body['device'].upper()} · "
            f"单次 ≤ {body['timeout']} 秒 · 总预算 {body['seconds_budget']} 秒",
            "数据 " + body["dataset"] + " · " + body["split"],
            "评价 " + body["protocol"],
            "停止条件 " + body["stop_rule"],
            "命令 " + serial(body["command"]) + f" · seed {body['seed']}",
            "环境 " + body["environment"] + " · 权重 " + body["weights"],
        ]
        if body.get("constraints"):
            lines.append("约束 " + body["constraints"])
        if body.get("target"):
            lines.append("达标即停 " + serial(body["target"]))
        if body.get("assets"):
            lines.append("资产 " + serial(body["assets"]))
        for mode, ref in body.get("input_refs", {}).items():
            lines.append(("只读数据集" if mode=="dataset" else "只读权重")
                         + f" · {ref['label']} · {ref['files']} 项 · {ref['bytes']:,} 字节 · 版本 {ref['version']}")
        if body.get("output_files"):
            lines.append("独立运行目录内的输出文件（每份最多 1 MiB）" + serial(body["output_files"]))
        if body.get("evaluation_files"):
            lines.append(
                "向本版专用目录写入评价文件（每份最多 1 MiB）"
                + serial(body["evaluation_files"])
                + "。重建成功后另行验收，此处批准运行不会清理任何旧结果。"
            )
        if body.get("retry_of"):
            lines += [
                "重跑 "
                + body["retry_of"]
                + " · "
                + body["failed_reason"]
                + " · 上次 "
                + str(body.get("failed_seconds"))
                + " 秒"
            ]
        if kind == "high_gpu":
            lines += [
                "测算 " + serial(body.get("estimate") or "未完成可信测算"),
                "设备 "
                + str(body.get("gpu") or "未定")
                + " · 显存 "
                + str(body.get("memory_mib") or "未知")
                + " MiB",
                "预计单项 "
                + str(body.get("hours") or "未知")
                + " GPU 小时，合计预算 "
                + str(body.get("gpu_budget") or "待确认")
                + " GPU 小时",
                "估算依据 " + str(body.get("basis") or "未填"),
            ]
            if not hub.gpu_enforced:
                lines.append("GPU 真实执行未验收，只能退回调整。")
        lines += [
            str(i)
            + "  ·  "
            + ("，".join(f"{k} = {v}" for k, v in sorted(cfg.items())) or "默认参数")
            for i, cfg in enumerate(candidates, 1)
        ]
        if body["device"] == "cpu" or hub.gpu_enforced:
            if run:
                desc = "限已核验合成 CPU 样例，关页继续，到时停止，无自动重跑。"
                options.append(option(RUN, desc))
                if len(candidates) > 1:
                    options.append(
                        option(RUN_SOME, "填写编号，如 1,3，按 Ctrl+Enter。" + desc, True)
                    )
            options.append(
                option(ALL, "只批准清单，由主 Agent 或研究者决定顺序。执行仍需有效控制权。")
            )
            if len(candidates) > 1:
                options.append(option(SOME, "只批准所填编号，例如 1,3，按 Ctrl+Enter。", True))
        options.append(option(REVISE, "写明要调整的参数并提交。修改后须重新审批。", True))
    elif kind=="continuation":
        lines += [("模拟监护器 · " if body.get("simulated") else "本机 GPU · ")+"已停训并释放设备", "本 Idea 累计 GPU 小时 "+str(body["usage"]["used"]),
                  "实际 GPU 秒明细 "+serial(body["charges"]), "训练 loss "+serial(body["train"]),
                  "验证 loss "+serial(body["val"]), "指标 "+serial(body["score"]),
                  "最佳检查点 "+body["checkpoint"]+" · "+str(body["best"]),
                  "证据缺口 "+body["gap"], "建议追加 "+str(body["hours"])+" GPU 小时",
                  "预期收益 "+body["benefit"],"停止条件 "+body["stop"],"其他排队 "+serial(body["waiting"])]
        options=[option(APPROVE,"仅指定检查点重新排队，原额度不重置"),option("转外机","仅生成本地交接说明")]
    elif kind in ("idea", "inherit"):
        idea = c.get(d["idea"], "idea")
        lines += [
            body["goal"],
            "研究限制 " + (idea["constraints"] or "未指定"),
            "验收 " + (idea["acceptance"] or "未指定"),
        ]
        if body["parents"]:
            lines += describe_parents(body["parents"])
            options = [
                option(GOALS, "仅带入各来源的研究目标。"),
                option(
                    CUSTOM,
                    "按来源顺序分行或分号分开，例如 代码+目标；失败经验。第一份代码作为主起点。",
                    True,
                ),
            ]
        else:
            options = [option(APPROVE, "激活此 Idea，按当前验证策略调度。")]
    elif kind == "reconstruction":
        keep, older = body["keep"], body["older"]
        lines += [
            f"模型组 {body['model']} · 数据集 {body['dataset']} · 划分 {body['split']}",
            f"保留新版 {keep['version']}（第 {keep['number']} 版，{keep['id']}），"
            f"{keep['count']} 个文件，共 {keep['bytes']:,} 字节。",
            "已收到成功回执并核验清单。请先在研序看板的「任务与实验 → 重建结果」查看效果。",
        ]
        if older:
            lines += [
                f"确认后永久清理下列 {len(older)} 版已登记的重建和可视化结果，"
                f"共 {body['count']} 个文件，{body['bytes']:,} 字节。",
                *[
                    f"将清理 {r['version']}（第 {r['number']} 版，{r['id']}）· "
                    f"{r['count']} 个文件，{r['bytes']:,} 字节"
                    for r in older
                ],
                "保留模型权重、代码、配置、原始数据、日志和指标。确认后无法撤销文件删除。",
            ]
        else:
            lines.append("本次只确认新版，无旧文件需要清理。")
        options = [
            option(KEEP_OUTPUTS, "不删除任何文件，之后可从看板重新提交验收。"),
            option(
                REPLACE_OUTPUT if older else ACCEPT_OUTPUT,
                "我已查看重建效果，确认本版可用。" + ("同意清理列出的旧结果。" if older else ""),
            ),
        ]
    elif kind == "question":
        lines += [body["context"], body["options"], "建议 " + body["recommendation"]]
        options = [option(REPLY, "填写回复后按 Ctrl+Enter。答复不授予实验权限。", True)]
    else:
        if kind == "notify":
            lines += [
                "本次可能消耗你的模型调用额度。只在申请看板的交互授权有效期间派发。",
                "实验结束、出错或研究决定返回时，向主会话发送事件，请其分析或修复。",
                "目标 " + body["thread"],
                "提供方 " + body["instance"] + " · 模型 " + body["model"],
                f"最多 {body['turns']} 个唤起回合，有效 {body['minutes']} 分钟。回合数不等于 API 请求数。",
                "不授予训练、扩容和实验重跑权限。结束交互后不启动新回合。",
            ]
        elif kind == "link":
            lines += [
                "项目总管（只读，可提议干预）"
                if body["role"] == "manager"
                else "Idea 主会话（读写本 Idea 方案、申请实验、登记获批配置，不可自批）",
                "目标会话 " + body["thread"],
                body.get("label", ""),
                "核对会话 ID 与申请来源后再批准。旧关联和权限将撤销。",
            ]
            if body.get("old_thread"):
                lines += ["原会话 " + body["old_thread"]]
        elif kind == "probe_limit":
            before = body["before"]
            lines += [
                "演练账户" if body["simulated"] else "真实测算账户",
                f"总额度从 {hours_text(before['total'])} 调整到 {hours_text(body['hours'])} GPU 小时，含此前追加。",
                f"已用 {hours_text(before['used'])}，预占 {hours_text(before['reserved'])} GPU 小时。",
                "仅调整此 Idea 的测算总额度，不清零用量，不批准训练。",
            ]
        elif kind == "credit":
            previous = body["before"]["remaining"]
            if "hours" in body:
                amount = body["hours"]
            else:
                previous, amount = previous / HOUR, body["seconds"] / HOUR
            lines += [
                "演练账户" if body["simulated"] else "真实测算账户",
                f"剩余 {hours_text(previous)} GPU 小时，申请追加 {hours_text(amount)} GPU 小时。",
                body["reason"],
            ]
        elif kind in ("manager","direction"):
            lines += [
                body["why"],
                "当前 " + serial(body["before"]),
                "拟修改 " + serial(body["changes"]),
            ]
        elif kind == "control":
            lines += [body["text"]]
        elif kind == "local_import":
            budget = body.get("budget")
            ref = body.get("mode") in ("dataset","weights")
            if budget:
                lines += [
                    f"磁盘预算不足。处理及预留共需 {budget['needed']:,} 字节，"
                    f"可用 {budget['remaining']:,} 字节。" + (f"总上限 {budget['limit']:,} 字节。" if budget["limit"] is not None else "按磁盘实际可用空间分配。"),
                    "请先释放空间。批准仅重试此次申请，不提高磁盘上限。",
                ]
            lines += [
                "Windows 来源 " + body["source"],
                "仅当前 Idea 主会话可读取" if d["idea"] else "供项目总管读取",
                f"纳入 {body['included']} 项，排除 {body['excluded']} 项，共 {body['bytes']:,} 字节。",
                "前 8 项 " + serial(body["sample"]),
                "清单指纹 " + body["signature"],
                ("只读引用原件，校验后登记 SHA-256。" if ref else "仅复制到研序快照。")
                + "读取的分片可能发送给模型提供方。原文件不变，不授权实验。",
            ]
        elif kind == "activation":
            lines += [body["goal"], "激活后可创建方案。自主模式下可直接提交受管 CPU 实验。"]
        elif kind == "batch":
            lines += [
                f"共 {body['max_jobs']} 个隔离 CPU 作业，预算 {body['seconds_budget']} 秒，关页继续，无自动重跑。",
                "UTC 截止 "
                + dt.datetime.fromtimestamp(body["expires"], dt.timezone.utc).isoformat(),
            ]
            for task in body["tasks"]:
                t = c.get(task, "task")
                lines.append(t["name"] + " · " + t["commit"][:10] + " · " + serial(t["config"]))
        else:
            lines += [serial(body)]
        options = [option(APPROVE, "只允许上列操作。")]
    if kind not in ("question", "reconstruction"):
        options.append(option(REJECT, "不改变授权，不启动实验。"))
    return [str(x) for x in lines if x], options


def make_payload(c, d, job, hub):
    lines, choices = format_question(c, d, hub)
    p = c.project()
    prefix = LABELS[d["type"]] + " · " + d["title"]
    issue = job.get("reason")
    if issue:
        lines.insert(0, "上次未生效 · " + issue)
    subject = c.get(d["idea"], "idea")["name"] if d["idea"] else "项目"
    heading = p["name"] + " / " + subject
    until = (
        dt.datetime.fromtimestamp(d["expires"], dt.timezone.utc)
        .astimezone()
        .strftime("%m-%d %H:%M %z")
    )
    question = "　｜　".join(
        [heading, *lines, "截止 " + until, "编号 " + d["id"] + " · " + d["signature"][:10]]
    )
    require(len(question.encode("utf8")) <= 60000, "申请内容过长，请拆为多个清单")
    return {
        "key": fingerprint([job["id"], d["id"], d["signature"], d["revision"]]),
        "title": scrub("研序 · " + p["name"][:30] + " / " + prefix[:82]),
        "question": scrub(question),
        "choices": choices,
    }


def selections(d, reason):
    values = [v.strip() for v in re.split(r"[;；\n]+", reason) if v.strip()]
    parents = d["details"]["parents"]
    require(len(values) == len(parents), "每个来源提供一组选择，用分号隔开")
    result = []
    primary = False
    for text, p in zip(values, parents):
        choices = re.split(r"[+、,，\s]+", text)
        take = [next((k for k, v in TAKES.items() if item in (k, v)), "") for item in choices]
        require(
            all(p["counts"].get(k) for k in take) and len(set(take)) == len(take),
            "有来源缺少所选材料或重复选择",
        )
        first = not primary and "code" in take
        primary |= first
        result.append(
            {"idea": p["idea"], "snapshot": p["snapshot"], "take": take, "primary": first}
        )
    return result


def parse_answer(d, payload, answer):
    choice = answer["choice"]
    spec = next((i for i in payload["choices"] if i["value"] == choice), None)
    require(spec, "回复不属于原申请的选项", "SCOPE_DENIED")
    reason = answer.get("reason") or ""
    require(
        isinstance(reason, str) and (not spec["requireReason"] or reason.strip()), "请补充必要信息"
    )
    args = dict(
        id=d["id"],
        revision=d["revision"],
        signature=d["signature"],
        decision="answer"
        if choice == REPLY
        else "reject"
        if choice in (REJECT, REVISE, KEEP_OUTPUTS)
        else "approve",
        note=reason.strip(),
    )
    if d["type"]=="continuation" and choice=="转外机":
        args["external"]=True
    if d["type"] == "reconstruction" and choice in (ACCEPT_OUTPUT, REPLACE_OUTPUT):
        require(
            (choice == REPLACE_OUTPUT) == bool(d["details"]["older"]),
            "重建清理范围与选项不符", "SCOPE_DENIED",
        )
        args["usable"] = d["subject"]
    if choice in (SOME, RUN_SOME):
        values = re.split(r"[、,，\s]+", reason.strip())
        require(
            values and all(re.fullmatch(r"[1-9][0-9]{0,2}", v) for v in values),
            "请填写明确的候选编号，例如 1,3",
        )
        args["selected"] = [int(x) for x in values]
    if choice in (RUN, RUN_SOME):
        args["run_selected"] = True
    if choice in (GOALS, CUSTOM):
        args["parents"] = selections(
            d, reason if choice == CUSTOM else ";".join("目标" for _ in d["details"]["parents"])
        )
    return args
