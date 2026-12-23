# 研序 · Yanxu v0.5.1

研序把科研项目、实验记录和资源调度接到 T3 Code。每个项目一个总管，每个 Idea 一个主会话。实验输入、版本、负结果和决定保存在 WSL，关闭对话后仍可接手。

Yanxu is a local research manager for T3 Code on Windows and WSL. It provides per-Idea research memory, supervised decisions, reproducible CPU and GPU experiments, and a dashboard. [Agent install guide](AGENT_INSTALL.md) · [Release notes](CHANGELOG.md)

## 让 Agent 安装

> 请从 https://github.com/GeoffreyLiang/Yanxu 安装 v0.5.1。先读 AGENT_INSTALL.md，检查环境，保留现有 T3 配置和会话，安装后启动本机看板并验证两个服务。不要导入真实数据、登录付费模型或自动启用 GPU。

面向 Windows x64、WSL Ubuntu 普通用户和 T3 Code 0.1.17 x64。使用预构建界面，安装无需 npm 构建。进入克隆目录后，在 PowerShell 中运行下面两条命令。

~~~powershell
.\install.ps1 -CheckOnly
.\install.ps1 -Localhost -Start
~~~

默认地址为 [本机看板](http://localhost:18327)。仅在可信的个人电脑上使用 -Localhost。省略该选项时由启动器签发临时登录链接。

## 使用前了解

- 新安装默认使用自主验证。激活方向后，CPU 核验、迭代、重选和修复重跑可自动排队。绑定模型后自动唤起可能产生费用，应用不设 API 费用上限。可暂停或停止工作。
- 切换方向、调整硬性要求、有限续训、重要删除和变更权限需确认。普通进度查询不弹审批卡，同一审批只提醒一次。
- Windows 数据可登记为受控快照或只读引用。读取的内容可能进入模型上下文。不要把私有数据、访问令牌或本机配置提交到仓库。
- 单卡 GPU 执行需在本机另行验收。每个 Idea 的本机验证共享 8 GPU 小时，任务结束并确认释放显卡后轮换。尚未验收的机器保持关闭。
- 从 v0.0.2 升级会备份本地配置，保留旧设置。默认不自动开放新的无人值守权限。

## 使用文档

[安装与升级](AGENT_INSTALL.md) · [操作与恢复](docs/操作与恢复.md) · [审批和预算](docs/自主验证与验收.md) · [单卡 GPU](docs/GPU自动执行.md) · [接口](docs/接口与隔离边界.md) · [验收范围](docs/验收记录.md)
