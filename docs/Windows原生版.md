# 研序 v0.6.0 · Windows 原生版

## 直接使用

在日常 Windows T3 的项目列表里打开科研项目。每个项目有一个科研总管，每个已激活的 Idea 有一个主会话。从[本机看板](http://localhost:18327)的「科研对话」也能打开对应窗口并复制项目工作区路径。新会话在日常 Windows 环境。

第一次接续旧研究可以直接说下面这句话。

> 先读研序摘要、研究接续和历史对话，核对现有代码版本、结论和剩余额度。接着上次的进度往下做，不重复跑已经有结果的实验。

总管可跨 Idea 汇报进展和提出建议。Idea 主会话可以在自己的工作目录直接编写、测试、调试和整理报告。让它用 yanxu_workspace 的 checkout、diff、commit 操作即可把本机草稿登记到研序版本库。检出按提交号分目录，重试不覆盖已有草稿，删除方案中的文件需逐项列明。提交成功后使用新版本号。

新 Idea、改变研究方向或硬条件、总管代改、清理重要成果、额外续训按原有规则确认。已激活方向内的普通实验、修复迭代、调整参数和分析无需再开一张研序审批。T3 的工具权限提示独立存在。手机和桌面进入同一个日常 T3 实例的「研序 · 科研中心 → 科研待审与进度」，网页也可通过看板打开 T3 Workflows。只处理已核验的人工回执。研究聊天文字不直接生效为审批。

## 目录与数据

下表中 DataDir 表示安装时选择的数据目录，默认 %LOCALAPPDATA%\YanxuNative。

| Windows 路径 | 内容 |
|---|---|
| `DataDir\workspaces\<项目 ID>\manager` | 总管工作目录 |
| `DataDir\workspaces\<项目 ID>\<Idea ID>` | 本 Idea 的草稿、报告、历史对话和接续索引 |
| `DataDir\hub\state\hub.db` | 项目、Idea、研究记忆、预算、任务和审批账本 |
| `DataDir\hub\projects\<项目 ID>\trees\<方案 ID>` | 已登记方案的 Git 工作树，应通过研序提交 |
| `DataDir\hub\projects\<项目 ID>\runs\<任务 ID>` | 运行版本、日志、回执和 output |
| `DataDir\hub\projects\<项目 ID>\reconstructions\<版本 ID>\output` | 各版本重建成果 |
| `DataDir\hub\imports` | 导入快照。原始数据集和权重仍保存在原处 |
| `DataDir\environments\cpu` 和 `gpu` | 专属科研运行库，和其他 Conda 工程分开 |
| `DataDir\tests` 和 `demo` | 隔离验收、合成演练 |

旧 Linux 文件引用保留登记签名和内容摘要，打开时解析为 Windows 盘符并核对 Windows 文件身份。新路径直接采用 Windows 形式。执行器用文件句柄读取已登记数据，核对 SHA-256 后给本次进程提供只读临时副本。大数据输入会增加启动时间和临时磁盘占用。单独引用不会把原始数据长期复制一份。

## 调度与隔离

- CPU 使用全部可用逻辑核，整机 CPU 或内存达到 80% 后停止新增派发。CPU 达线不抢占，内存压力和项目暂停会暂停 CPU 任务。单次最长两小时。自动 CPU 任务单输出文件最高 10 GiB，受实际磁盘余量约束。
- 开发时验证过的 CPU 运行库为 Python 3.10、NumPy 2.2.6、SciPy 1.15.3、Open3D 0.19、Numba 0.65 和 PyTorch 2.10 CPU 版。GPU 验证环境为 Python 3.13、PyTorch 2.8 CUDA 12.8、NumPy 2.3.5、SciPy 1.16.3 和 Numba 0.62.1。
- 每个 Idea 累计 8 GPU 小时。单个推理或评估申报不超过 8 GiB 时全机最多并发 3 项，另为每项留 1 GiB。训练、微调和续训独占。相同 Idea 同卡重叠时段只扣一次。进程树通过 Job Object 回收，结合监护回执、设备标识和剩余显存复查释放。外部程序可能占卡。显存按申报和 PyTorch 分配器限制，驱动不提供硬分区。
- 受管实验使用每次独立的 AppContainer。只有声明的输出槽位和临时目录可写。原始文件、其他任务和服务数据库不向实验授予写权限。普通 T3 主会话保留客户端的权限提示。原生程序和用户授权的外部命令不自动进入研序计量，勿通过额外授权绕过数据保护。
- 正式实验使用 round.propose。通过 YANXU_DATASET、YANXU_WEIGHTS、YANXU_OUTPUT_DIR 读取路径，用 pathlib.Path 组合。训练最佳检查点写 YANXU_CHECKPOINT，获批续训从 YANXU_RESUME 恢复。检测为无效的检查点不能复用。

## 安装与维护

[安装手册](../AGENT_INSTALL.md) 说明依赖和预检。从项目目录运行 .\ops\research.ps1 -Action status、verify、open 或 stop。停止前核对实验和模型回合。使用 -Standalone 只试用本地服务，不连接日常 T3。数据保存在源码目录之外。

- CPU 和可选 GPU 前缀应为专用 Windows 科研环境。第三方 Linux 扩展和自定义算子需单独验证。原始文件不会被改写。大型输入在实验期间占用临时磁盘空间。
- 启用单卡 GPU 前，先用 -GpuPrefix 安装专属环境。仅在用户同意且显卡空闲时运行 python.exe -B -X utf8 -m tests.win_live --gpu。确认隔离测试通过，再把本机生成的 outputs/win-native/cuda.json 中的 profile 值填入 local.json 的 gpu_key，空闲时重启并复核看板。不要复用其他机器的设备标记。
- 手机审批需要已配对的 Android T3。用户同意添加科研中心及发送测试待审后，在项目目录运行 python.exe -I -B -X utf8 ops/phone_host.py install，再运行 python.exe -B -X utf8 -m server.mobile init --root "<DataDir>\hub" 绑定唯一的设备，空闲时重启。后台锁屏推送需另行验证。
- 运行 python.exe -B -X utf8 -m tests.win_regression 和 python.exe -B -X utf8 -m tests.win_approval 可做本地回归。tests.win_t3_live 还需要已配置的 T3、Codex CLI、Node、web 目录的依赖、Chromium 和 zstandard，使用本机模拟模型。
- 可选只读知识库适配器由 YANXU_KB_PYTHON 和 YANXU_KB_CLIENT 指定。未配置时显示离线。

## 从旧 WSL 工作区迁移

仅迁移时需要 WSL。先备份并停止旧研序，核对没有在跑的任务、模型回合或待审操作。保留旧数据供回退。使用全新源码目录执行 install-windows.ps1，加上 -ForMigration 和 -CpuPrefix，选定尚不存在的 -DataDir。迁移时不要传 -Start。把下方用户、路径替换为实际值。

~~~powershell
$sourceArgs = @('--target','C:\Research\YanxuNative\hub','--distro','Ubuntu','--user','researcher','--source','~/research-hub')
foreach ($step in 'stage','references','prepare','verify') {
    python.exe -B -X utf8 -m ops.win_migrate $step @sourceArgs
    if ($LASTEXITCODE -ne 0) { throw 'Migration failed' }
}
python.exe -B -X utf8 -m ops.win_switch info
~~~

适用于已有 T3 桌面绑定、完整数据库及原始文件仍可访问的工作区。核对清单、文件数量、源数据校验结果和目标 T3 后运行 python.exe -B -X utf8 -m ops.win_switch bind。验证新会话和归档后，运行 python.exe -B -X utf8 -m ops.win_switch activate，再运行 .\ops\research.ps1 -Action open。

旧会话迁移文字，不重放历史命令。原 T3 登录和模型配置由原环境保管。失败时保留副本检查，避免重复绑定或并行调度。回退前保存切换后新增的数据并停止新服务。
