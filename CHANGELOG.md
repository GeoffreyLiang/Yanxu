# Yanxu v0.6.0 · Windows Native

- 新增 Windows 原生后台、命名管道、AppContainer 实验隔离与 Job Objects 进程回收。
- 接入日常 Windows T3，自动创建总管与 Idea 主会话。新增 yanxu_workspace，支持本地草稿检出、差异和提交。
- 统一审批、原始文件校验、交接和版本管理。迁移工具将旧会话文字归档。
- CPU 按主机负载调度。GPU 支持轻量推理与评估共享、训练独占、同一 Idea 重叠时间合并计费。
- 新的 install-windows.ps1 支持原生安装与独立试用。原 install.ps1 保留 WSL 兼容路径。详见 [Agent 安装手册](AGENT_INSTALL.md)。

# Yanxu v0.5.1

## 本次更新

- 已激活方向内的 CPU 核验、迭代、重选和修复重跑自动调度。方向变更、重要清理和有限续训保留独立审批。
- 新增 Windows 输入快照、数据集和权重只读引用、供应商配置，以及跨项目的手机审批入口。同一待审卡不重复展示。
- 增加按 Idea 累计的 8 GPU 小时预算、单卡任务轮换、强制停训及检查点恢复。GPU 默认为关闭，需在目标机器通过独立验收。
- 按 WSL 和虚拟磁盘所在卷的实际空间分配容量。安装器支持预检、离线安装和旧版配置迁移。

## 升级注意

新装启用自主 CPU 验证，已绑定的模型可能产生调用费用。v0.0.2 升级默认保留旧版审批方式，可按需设置 autonomous。先备份工作区，等待任务结束后再升级。

[安装与升级](https://github.com/GeoffreyLiang/Yanxu/blob/v0.5.1/AGENT_INSTALL.md) · [使用说明](https://github.com/GeoffreyLiang/Yanxu/tree/v0.5.1/docs)

117 项回归通过。已验证离线安装、模拟旧配置升级和单张 RTX 5090 上的合成训练及推理。未验证在线下载、其他 GPU 或多卡环境。
