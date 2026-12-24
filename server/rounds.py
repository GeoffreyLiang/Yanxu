"""从冻结的轮次生成候选。签名锁住代码、输入、方法、资源与范围。"""

import itertools
import re
import time

from .capacity import valid_number
from . import autonomy
from .ideas import field
from .local_imports import input_refs
from .meter import require_measurement
from .output_contract import evaluation_file
from .rules import (
    attempt_allowed,
    fingerprint,
    require,
)
from .safety import relative_file
from .storage import now
from .works import python_args


def integer(v, lo, hi, key):
    require(valid_number(v, lo, hi, True), f"{key} 应为 {lo} 到 {hi} 的整数")
    return v


def config_args(plan, config):
    args = plan["command"][:]
    for key, value in sorted(config.items()):
        args += ["--" + key, str(value)]
    if plan.get("seed_flag"):
        args.extend([plan["seed_flag"], str(plan["seed"])])
    return python_args(args)


def configs(plan):
    sp = plan["space"]
    keys = sorted(sp)
    return [
        dict(zip(keys, v))
        for v in itertools.islice(itertools.product(*(sp[k] for k in keys)), plan["max_count"])
    ]


class Rounds:
    def round_list(self, c, a):
        v = c.get(a["variant"], "variant")
        result = []
        for row in c.items("round", variant=v["id"]):
            attempts = c.items("task", round=row["id"])
            result.append(
                {
                    **{
                        k: row.get(k)
                        for k in (
                            "id",
                            "revision",
                            "name",
                            "commit",
                            "status",
                            "device",
                            "space",
                            "max_count",
                            "seconds_budget",
                            "timeout",
                            "retries",
                            "target",
                            "stop_rule",
                            "decision",
                            "candidates",
                            "selected",
                            "estimate",
                            "retry_of",
                        )
                    },
                    "attempts": [
                        {k: t.get(k) for k in ("id", "status", "config", "previous", "goal_hit")}
                        for t in attempts
                    ],
                }
            )
        return {"items": result}

    def round_propose(self, c, a):
        c.project()
        auto=autonomy.enabled(c)
        if auto:
            a=dict(a)
            a.setdefault("timeout",7200)
            a.setdefault("seconds_budget",a["timeout"])
            a.setdefault("retries",3)
        v = c.get(a["variant"], "variant", a["revision"])
        idea = c.get(v["idea"], "idea")
        require(idea["status"] == "active" and v["status"] != "conflict", "想法未激活或存在冲突")
        require(v["commit"] == a["commit"], "提交已变化，请刷新", "STALE_REVISION")
        paths = c.repo.paths(v["commit"])
        cmd = python_args(a["command"])
        refs = input_refs(c, v["idea"], a)
        dataset = a["dataset"] if "dataset" in refs else relative_file(a["dataset"])
        require(
            cmd[0] in paths and (dataset in paths or "dataset" in refs), "入口或数据文件未锁定在此版本", "MISSING_INPUT"
        )
        space = a["space"]
        require(isinstance(space, dict) and len(space) <= 12, "搜索空间应为参数名到候选列表的映射")
        for k, values in space.items():
            require(
                re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]{0,46}", k)
                and isinstance(values, list)
                and 0 < len(values) <= 100
                and all(type(x) in (str, int, float) and len(str(x)) <= 160 for x in values),
                "参数名称或候选值无效",
            )
            require(len(set(values)) == len(values), "相同参数不能重复登记")
        target = a.get("target")
        if target is not None:
            require(
                target.get("op") in (">=", "<=")
                and field(target, "metric", 100)
                and valid_number(target.get("value"), -1e20, 1e20),
                "达标条件无效",
            )
        seed = integer(a["seed"], 0, 2**32 - 1, "随机种子")
        seed_flag = a.get("seed_flag", "")
        require(
            not seed_flag or re.fullmatch("--[A-Za-z][A-Za-z0-9_-]+", seed_flag), "种子参数无效"
        )
        timeout = integer(a["timeout"], 1, 604800 if a["device"] == "gpu" else (7200 if auto else 1800), "每次秒数")
        limit = integer(a["max_count"], 1, 100, "最大组合数")
        seconds = integer(
            a["seconds_budget"], timeout, 2592000 if a["device"] == "gpu" else (720000 if auto else 86400), "累计秒数"
        )
        retries = integer(a["retries"], 0, 10, "重试预算")
        device = a["device"]
        require(device in ("cpu", "gpu"), "请选择设备")
        outputs = a.get("evaluation_files", [])
        require(
            isinstance(outputs, list)
            and (auto or len(outputs) <= 32)
            and (not outputs or device == "cpu")
            and all(evaluation_file(f) and "/" not in f for f in outputs)
            and len({f.casefold() for f in outputs}) == len(outputs),
            "请提供不重名的点云、网格或图像文件名，不接收目录",
        )
        inputs = {}
        for k in ("method", "protocol", "split", "environment", "weights", "stop_rule"):
            inputs[k] = field(a, k, 1300)
        if inputs["weights"] not in ("none", "无") and "weights" not in refs:
            require(
                relative_file(inputs["weights"]) in paths, "缺少冻结的权重输入", "MISSING_INPUT"
            )
        files = a.get("repair_files", [])
        require(
            isinstance(files, list) and set(files) <= set(paths) and dataset not in files,
            "修复范围越界",
        )
        cost = {}
        if device == "gpu":
            cost = {k: a.get(k) for k in ("gpu", "memory_mib", "hours", "gpu_budget", "basis")}
            if a.get("probe"):
                cost.update(require_measurement(c, a["probe"], v))
        if a.get("retry_of"):
            old = c.get(a["retry_of"], "task")
            require(
                old["variant"] == v["id"] and old["status"] == "failed",
                "重跑必须关联同方案的失败记录",
            )
            cost.update(
                retry_of=old["id"],
                failed_commit=old["commit"],
                failed_seconds=old.get("seconds"),
                failed_reason=old["reason"],
            )
        replication = {}
        if v.get("reproduction"):
            values = a.get("paper_metrics", {})
            require(
                isinstance(values, dict)
                and len(values) <= 100
                and all(
                    isinstance(k, str) and len(k) <= 100 and valid_number(n, -1e30, 1e30)
                    for k, n in values.items()
                ),
                "论文对照值应为指标名与有限数值的映射",
            )
            replication = {
                "paper_metrics": values,
                "protocol_gap": field(a, "protocol_gap", 1500, True)
                or "未登记可比条件，不能据本次运行认定论文指标已复现",
                "comparable": a.get("comparable") is True
                and bool(values)
                and bool(a.get("protocol_gap", "").strip()),
            }
        assets = a.get("assets", [])
        require(isinstance(assets, list), "资产列表无效")
        asset_lock = []
        for key in assets:
            asset = c.get(key, "asset")
            require(asset["status"] != "deprecated", "资产已弃用")
            asset_lock.append({"id": key, "digest": asset["digest"], "version": asset["version"]})
        done = c.items("round", idea=v["idea"])
        parent = a.get("parent_round")
        if parent:
            require(c.get(parent, "round")["idea"] == v["idea"], "来源轮次不匹配")
        plan = dict(
            idea=v["idea"],
            variant=v["id"],
            commit=v["commit"],
            name=field(a, "name", 120),
            goal=idea["goal"],
            constraints=idea["constraints"],
            idea_revision=idea["revision"],
            command=cmd,
            dataset=dataset,
            dataset_blob=refs["dataset"]["version"] if "dataset" in refs else paths[dataset][1],
            space=space,
            target=target,
            seed=seed,
            seed_flag=seed_flag,
            timeout=timeout,
            seconds_budget=seconds,
            max_count=limit,
            retries=retries,
            device=device,
            repair_files=files,
            assets=asset_lock,
            **replication,
            **cost,
            **inputs,
        )
        # 冻结有序清单。允许提出稀疏组合，不允许审批后扩成笛卡尔积。
        if outputs:
            plan["evaluation_files"] = outputs
        if refs:
            plan["input_refs"] = refs
        results = a.get("output_files", [])
        if results:
            require((device == "cpu" or (auto and self.gpu_profile)) and not outputs and isinstance(results,list)
                    and ((auto and device=="cpu") or len(results)<=32) and all(isinstance(n,str) and relative_file(n)==n
                    and "/" not in n and not n.startswith(".") for n in results)
                    and len(set(results)) == len(results),
                    "请填写不重名的输出文件名，不能与重建评价文件混用")
            plan["output_files"]=results
        candidates = a.get("candidates", configs(plan))
        require(
            isinstance(candidates, list) and 0 < len(candidates) <= limit,
            "明确列出的候选数量超过上限",
        )
        for conf in candidates:
            require(
                isinstance(conf, dict)
                and set(conf) == set(space)
                and all(
                    any(type(x) is type(conf[k]) and x == conf[k] for x in vals)
                    for k, vals in space.items()
                ),
                "候选配置不在声明的参数范围",
            )
            config_args(plan, conf)
        require(len({fingerprint(x) for x in candidates}) == len(candidates), "候选重复")
        plan["candidates"] = candidates
        if auto and device=="gpu" and self.gpu_profile:
            from .meter import number,as_seconds
            if plan.get("hours") is not None:
                number(plan["hours"],"预计小时",0.000001)
            memory=number(a.get("memory_mib") or 4096,"显存 MiB",128,self.gpu_profile["total"]-1024,True)
            checkpoint=number(a.get("checkpoint_mib",128),"检查点大小",1,4096,True)
            cap=as_seconds(a["gpu_budget"]) if a.get("gpu_budget") is not None else seconds
            cap=min(cap,seconds,autonomy.GPU_SECONDS)
            policy=a.get("evidence_policy",{})
            require(isinstance(policy,dict),"请填写验证协议")
            if policy:
                number(policy.get("window"),"对照窗口",2,100,True)
                number(policy.get("delta"),"改善阈值",0)
                field(policy,"metric",80)
                require(type(policy.get("higher")) is bool,"请标明指标方向")
            plan.update(memory_mib=memory,gpu_profile=self.gpu_profile["key"],gpu_seconds=cap,
                        checkpoint_mib=checkpoint,evidence_policy=policy,gpu=self.gpu_profile["name"])
            plan["seconds_budget"]=max(seconds,timeout*len(candidates))
        if auto:
            if device=="cpu":
                plan["cpu_runtime"]=self.cpu_runtime.name if self.cpu_runtime else "system"
            return autonomy.schedule(self,c,plan,a,len(done)+1,parent)
        rec = c.create(
            "round",
            {
                **plan,
                "status": "pending",
                "signature": fingerprint(plan),
                "number": len(done) + 1,
                "parent_round": parent,
            },
        )
        kind = (
            "high_gpu"
            if device == "gpu"
            else ("scope" if parent else "next_round" if done else "round")
        )
        self._decision(c, kind, rec["id"], plan["name"], plan, plan["idea"], rec["revision"])
        c.event("round.proposed", rec["id"], idea=v["idea"], device=device, commit=v["commit"])
        return rec

    def approve_round(self, c, d, a):
        r = c.get(d["subject"], "round", d["subject_rev"])
        idea = c.get(r["idea"], "idea", r["idea_revision"])
        require(
            idea["status"] == "active"
            and r["status"] == "pending"
            and r["signature"] == d["signature"],
            "轮次或想法已发生变化",
            "STALE_REVISION",
        )
        require(
            r["device"] == "cpu" or self.gpu_enforced,
            "GPU 监控或执行边界尚未验收，不能批准训练",
            "CAPABILITY_MISSING",
        )
        v = c.get(r["variant"], "variant")
        require(v["commit"] == r["commit"], "方案版本已变化，请重新估算并申请", "STALE_REVISION")
        if r["device"] == "gpu":
            require(r.get("probe"), "缺少同版本测算", "NEEDS_APPROVAL")
            require_measurement(c, r["probe"], v)
        candidates = r.get("candidates") or configs(r)
        indices = a.get("selected", list(range(1, len(candidates) + 1)))
        require(
            isinstance(indices, list)
            and indices
            and all(type(x) is int and 1 <= x <= len(candidates) for x in indices)
            and len(indices) == len(set(indices)),
            "请指定有效且不重复的候选编号",
        )
        if r["device"] == "gpu":
            require(
                len(indices) * r["estimate"]["wall_seconds"] <= r["seconds_budget"]
                and r["estimate"]["wall_seconds"] <= r["timeout"],
                "所选方案预计超出预算",
                "NEEDS_APPROVAL",
            )
        return c.update(
            r,
            status="approved",
            decision=d["id"],
            approved_at=now(),
            candidates=candidates,
            selected=indices,
            approval_hash=fingerprint([d["signature"], indices]),
        )

    def _candidate(self, c, r, config):
        if r.get("autonomous"):
            frozen=autonomy.auto_scope(c,r)
            require(any(fingerprint(config)==fingerprint(x) for x in frozen["candidates"]),"候选不在冻结范围","SCOPE_DENIED")
            return
        d = c.get(r["decision"], "decision")
        selected = r.get("selected", [])
        require(
            selected
            and selected == d.get("selected")
            and d["subject"] == r["id"]
            and r.get("approval_hash") == fingerprint([d["signature"], selected])
            and fingerprint(d["details"]) == d["signature"] == r["signature"]
            and d["details"].get("evaluation_files", []) == r.get("evaluation_files", [])
            and d["details"].get("input_refs", {}) == r.get("input_refs", {})
            and d["details"].get("output_files", []) == r.get("output_files", [])
            and all(r.get(k) == v for k, v in d["details"].items())
            and r["candidates"] == (d["details"].get("candidates") or configs(r))
            and any(fingerprint(r["candidates"][k - 1]) == fingerprint(config) for k in selected),
            "该候选未获批准或旧版授权需要重新申请",
            "NEEDS_APPROVAL",
        )

    def round_revoke(self, c, a):
        c.require_human()
        r = c.get(a["id"], "round", a["revision"])
        require(r["status"] in ("approved","authorized"), "当前轮次未授权")
        r = c.update(r, status="revoked")
        for job in c.items("task", round=r["id"]):
            self.cancel(c, job, "撤销轮次授权")
        c.event("round.revoked", r["id"])
        return r

    def _inputs(self, c, r, commit):
        idea = c.get(r["idea"], "idea")
        require(idea["status"] == "active", "想法未激活", "NEEDS_APPROVAL")
        require(
            idea["constraints"] == r["constraints"] and idea["goal"] == r["goal"],
            "研究边界已改变",
            "NEEDS_APPROVAL",
        )
        paths = c.repo.paths(commit)
        refs = input_refs(c,r["idea"],r)
        require(refs == r.get("input_refs",{}), "引用版本已变化，请重新提案","STALE_REVISION")
        blob = refs["dataset"]["version"] if "dataset" in refs else paths.get(r["dataset"], [None,None])[1]
        require(
            r["command"][0] in paths
            and blob == r["dataset_blob"],
            "缺少代码、数据或划分",
            "MISSING_INPUT",
        )
        for asset in r["assets"]:
            obj = c.get(asset["id"], "asset")
            require(
                obj["status"] != "deprecated"
                and obj["digest"] == asset["digest"]
                and self.asset_valid(c, obj),
                "资产被修改、丢失或已弃用",
                "MISSING_INPUT",
            )
        if r.get("autonomous"):
            autonomy.auto_scope(c,r)
            return
        require(
            c.get(r["decision"], "decision")["status"] == "approved", "未获批准", "NEEDS_APPROVAL"
        )

    def _enqueue(self, c, r, config, previous=None, repair=None, deps=None, priority=0):
        require(r["status"] in ("approved","authorized"), "请先批准此轮实验", "NEEDS_APPROVAL")
        require(r["device"] == "cpu" or (r.get("autonomous") and self.gpu_profile), "训练设备准入受限", "CAPABILITY_MISSING")
        self._candidate(c, r, config)
        require(
            previous is None and repair is None,
            "修复重跑必须提交新一轮申请，附上失败任务和更新后的估算",
            "NEEDS_APPROVAL",
        )
        history = c.items("task", round=r["id"])
        left = attempt_allowed(r, history, config, previous)
        commit = r["commit"]
        self._inputs(c, r, commit)
        deps = deps or []
        for x in deps:
            dep = c.get(x, "task")
            if c.auth["role"] != "human":
                require(dep["variant"] == r["variant"], "前置依赖超出授权范围", "SCOPE_DENIED")
        command = config_args(r, config)
        plan = {
            k: r[k]
            for k in (
                "idea",
                "variant",
                "dataset",
                "dataset_blob",
                "split",
                "protocol",
                "method",
                "weights",
                "assets",
                "environment",
                "seed",
                "device",
                "timeout",
                "signature",
            )
        }
        task = c.create(
            "task",
            dict(
                **plan,
                autonomous=bool(r.get("autonomous")),
                retry_of=r.get("retry_of"),
                stage=r.get("stage"),
                evaluation_files=r.get("evaluation_files", []),
                input_refs=r.get("input_refs", {}),
                output_files=r.get("output_files", []),
                round=r["id"],
                commit=commit,
                command=command,
                attempt=len(history) + 1,
                previous=previous,
                config=config,
                priority=integer(priority, 0, 100, "优先级"),
                depends=deps,
                status="queued",
                phase="实验",
                reason="等待准入复查",
                grant_actor=None if c.auth["role"] == "human" or c.auth.get("binding") else c.actor,
                grant_binding=c.auth.get("binding"),
                queued=time.time(),
                dispatch_key=fingerprint([r["id"], config, previous]),
                name=r["name"],
                budget_at_enqueue=left,
            ),
        )
        c.event(
            "experiment.enqueued",
            task["id"],
            round=r["id"],
            idea=r["idea"],
            commit=commit,
            config=config,
        )
        return task

    def experiment_enqueue(self, c, a):
        p = c.project()
        require(not p["stopped"], "项目已停止")
        r = c.get(a["round"], "round", a["revision"])
        if r.get("autonomous"):
            autonomy.auto_scope(c,r)
            require(not a.get("repair") and not a.get("previous"),"修复请用 retry_of 关联原任务，重新提交版本")
            prior=c.items("task",round=r["id"])
            if a.get("all") is True and len(prior)==len(r["candidates"]):
                return {"tasks":[{k:v for k,v in t.items() if k!="lease"} for t in prior],"reused":True}
            if a.get("config") is not None:
                self._candidate(c,r,a["config"])
                for t in prior:
                    if fingerprint(t["config"])==fingerprint(a["config"]):
                        return {**{k:v for k,v in t.items() if k!="lease"},"reused":True}
        else:
            require(r["status"] == "approved", "需要审批此轮实验", "NEEDS_APPROVAL")
        if c.auth["role"] != "human":
            require(
                (r["device"] == "cpu" or (self.gpu_profile and r.get("autonomous")))
                and (
                    c.auth.get("variant") == r["variant"]
                    or (c.auth.get("transport") == "t3-mcp" and c.auth["idea"] == r["idea"])
                ),
                "短期凭据只能登记指定方案内获批的 CPU 候选",
                "SCOPE_DENIED",
            )
            require(not a.get("priority"), "执行者不能提升队列优先级", "SCOPE_DENIED")
        require(
            self.cpu_isolated or r["device"] != "cpu",
            "CPU 隔离未通过，禁止启动",
            "CAPABILITY_MISSING",
        )
        require(
            r.get("autonomous") or not any(g["status"] == "active" for g in c.items("batch")),
            "当前是限定批次，不能加入额外任务",
            "NEEDS_APPROVAL",
        )
        priority = a.get("priority", 0)
        if a.get("all") is True:
            attempted = [t["config"] for t in c.items("task", round=r["id"])]
            results = [
                self._enqueue(c, r, conf, priority=priority)
                for conf in [r["candidates"][i - 1] for i in r.get("selected", [])]
                if conf not in attempted
            ]
            require(results, "无剩余候选")
            return {"tasks": results}
        return self._enqueue(
            c, r, a["config"], a.get("previous"), a.get("repair"), a.get("depends"), priority
        )

    def dispatch_check(self, c, t, batch=None):
        p = c.project()
        require(not p["paused"] and not p["stopped"], "项目已暂停派发")
        r = c.get(t["round"], "round")
        require(
            r["status"] in ("approved","authorized") and r["signature"] == t["signature"], "轮次未获授权或已撤销"
        )
        require(self.cpu_isolated and t["device"]==r["device"] and t["timeout"]==r["timeout"], "执行设备或时限不匹配")
        if r["device"]=="gpu":
            require(r.get("autonomous") and self.gpu_profile and r["gpu_profile"]==self.gpu_profile["key"] and not batch,
                    "当前没有匹配的受控 GPU 执行器","CAPABILITY_MISSING")
            c.store.space((2+len(r.get("output_files",[])))*r["checkpoint_mib"]*(1<<20))
        self._candidate(c, r, t["config"])
        require(t["commit"] == r["commit"], "提交与审批记录不一致", "STALE_REVISION")
        self._inputs(c, r, t["commit"])
        require(
            all(c.get(k, "task")["status"] == "succeeded" for k in t["depends"]), "等待前置任务完成"
        )
        require(not any(x.get("goal_hit") for x in c.items("task", round=r["id"])), "本轮已达目标")
        require(config_args(r, t["config"]) == t["command"], "启动配置与批准范围不同")
        outputs = r.get("evaluation_files", [])
        require(t.get("input_refs",{}) == r.get("input_refs",{})
                and t.get("output_files",[]) == r.get("output_files",[]),
                "引用或输出超出批准范围","SCOPE_DENIED")
        require(
            t.get("evaluation_files", []) == outputs, "重建文件不在本次审批范围", "SCOPE_DENIED"
        )
        if batch:
            from .sample import verified_sample

            require(
                verified_sample(c.repo, self.resources, t),
                "批次代码输入未通过核验",
                "CAPABILITY_MISSING",
            )
            require(
                batch["status"] == "active"
                and t["id"] in batch["tasks"]
                and batch["expires"] > time.time(),
                "不在当前授权批次内",
            )
            require(
                t["idea"] in batch["ideas"] and t["round"] in batch["rounds"], "超出授权批次范围"
            )
        staging=sum(ref["bytes"] for ref in r.get("input_refs",{}).values()) if getattr(c.store,"native_daily",False) else 0
        c.store.space(staging+(p.get("manifest") or {}).get("size", 0) + 3145728 + (len(outputs or r.get("output_files",[])) << 20))
        c.repo.verify_original(p.get("manifest"))
        return r
