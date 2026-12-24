# 研序 0.6.0 · 本机 GPU 自动执行

Windows 部署参阅 [Windows 原生版说明](Windows原生版.md)。以下兼容环境使用 WSL Ubuntu、单张 NVIDIA GeForce RTX 5090，隔离进程只读挂载用户指定的 Python 3.10 和 PyTorch 2.8.0+cu129 依赖。无需切换 T3 客户端。查看「算力与调度」或 yanxu_summary 的 gpu_execution.available 检查当前状态。设备、驱动或关键运行库改变后需要重新验收。

## 提交与计量

在已激活 Idea 主会话使用 yanxu_research 的 round.propose，原有 CPU 方案保持不变。设备设为 gpu，用途为 training、finetune、inference 或 evaluation。单卡脚本必须真正使用 CUDA 并向标准输出打印含 metrics 数值字典的 JSON。只读输入仍使用研序登记的数据集和权重。由于环境隔离，任意 Windows 路径和任意 Conda 环境不能直接作为执行器输入。

| 参数 | 说明 |
|---|---|
| hours | 单项预估卡小时。超过本机验证规模时生成交接记录 |
| gpu_budget、seconds_budget | 本轮 GPU 小时及秒数，两者取小。省略 gpu_budget 时使用秒数预算 |
| timeout | 单任务秒数，实际执行还受本轮余额和 Idea 剩余额度约束 |
| memory_mib | 显存估计，缺省 4096 MiB。保留额外 1024 MiB 余量，限制 PyTorch 分配器，不是驱动级显存分区 |
| checkpoint_mib | 单文件限制，默认 128 MiB，上限 4096 MiB |

## 单卡调度

| 提交用途 | 派发方式 |
|---|---|
| inference 或 evaluation，单项 ≤ 8192 MiB | 全部项目合计最多 3 项同卡并发，同一 Idea 也能共享 |
| training、finetune、获批续训、其他用途或超过 8192 MiB 的推理和评估 | 单项独占，等待受管任务全部释放后启动 |

按真实用途和显存峰值提交。看板显示共享或独占模式，Agent 可查看 yanxu_summary.gpu_execution.sharing 和 gpu_jobs。共享按声明的用途和显存判断，无法从任意 Python 代码证明计算负载。显存预占包含每项余量，同时核对启动前的可用显存和当前余量。队列中可执行的独占任务会挡住后到的共享任务。已有任务不抢占。显存不足、进程身份不明或释放待核实时不加派。

任务预占和派发共用数据库事务。独立监护进程记录每个任务的原始占卡时长，包含 CUDA 初始化和退出，排队及输入核验不扣时。每个 Idea 累计 8 GPU 小时，失败和取消也计实际用量。同一 Idea 在同一张卡上按重叠区间合并，每段连续占用向上取整到秒。例如一项从第 0 秒运行到第 10 秒，另一项从第 4 秒运行到第 12 秒，合计扣 12 秒。不同 Idea 独立记账。同一轮候选也按区间合并，另受本轮预算约束。既有串行记录不重新计价。

共享期间逐项核实进程组退出，只接受同组已验证的其他执行器持有设备。最后一项结束时还会核实运行环境提供的进程或设备归属信息和显存回落。驱动或系统调度异常可能延迟退出，超过时限按实计量。独占仅覆盖研序受管任务，外部 Windows 程序仍可能占卡，研序不终止外部进程。多物理卡尚未实机验收。

## 检查点与有限续训

训练脚本应主动保存最佳状态到 YANXU_CHECKPOINT（best.pt），并根据 YANXU_SAVE_AT 和 YANXU_DEADLINE 两个 Unix 秒时间戳预留保存和退出时间。停止时限由独立监护进程强制执行。暂停、异常和硬停止只能保留已写入的文件。要续训时，脚本应从 YANXU_RESUME 指向的已核验只读文件恢复模型及优化器等状态。没有该变量时正常启动。

需要研序评估短程续训的训练须预先在 evidence_policy 中指定 window、delta、metric、higher。脚本将验证记录写至 YANXU_HISTORY（history.json），包含 history 数组、best_checkpoint、answered、extra、gap、benefit、stop。每个检查点包含训练 loss 数值 train、验证 loss 数值 val、预设指标字段、与当前轮次一致的 protocol、split 为 validation，以及唯一字符串 checkpoint。最近三个连续窗口需满足验证改善超过波动等条件，最好检查点需匹配。额外卡小时只用于指定续训，审批前释放设备，审批后重新排队。证据缺失或目标已达均不自动续训。独立测试集不参与判断。

## WSL 验收与启用

先安装研序，在 WSL 用户主目录中准备可信的独立 Python 3.10 环境和 CUDA 版 PyTorch。只读挂载该环境的 Python 可执行文件与 lib 目录，不能包含私人配置或凭据。环境路径填入 local.json 的 gpu_runtime 字段，例如 ~/miniconda3/envs/yanxu-gpu。

确认同意使用本机显卡，等待其他 GPU 工作结束后，在 Ubuntu 工程目录运行下面的隔离测试。

~~~bash
python3 -EsB -m tests.gpu_live --run-rtx-test
~~~

只有本机测试成功并输出 PASS 后，才将本次生成的 outputs/gpu-sharing-live.json 中的 profile 值写入 local.json 的 gpu_key。保持 autonomous 为 true。确认工作区空闲后重启服务，并在看板核对状态。默认配置不携带任何机器的设备标记。

关闭自动执行时，先暂停项目并确认显卡已释放，再移除 gpu_key 并重启。设备、驱动或运行环境变化后需复测。详见[发布验收](验收记录.md)。
