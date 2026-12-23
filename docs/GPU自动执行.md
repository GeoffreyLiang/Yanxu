# 研序 0.5.1 · 本机 GPU 自动执行

本机部署使用 WSL Ubuntu、单张 NVIDIA GeForce RTX 5090，隔离进程只读挂载用户指定的 Python 3.10 和 PyTorch 2.8.0+cu129 依赖。无需切换 T3 客户端。查看「算力与调度」或 yanxu_summary 的 gpu_execution.available 检查当前状态。设备、驱动或关键运行库改变后需要重新验收。

## 提交与计量

在已激活 Idea 主会话使用 yanxu_research 的 round.propose，原有 CPU 方案保持不变。设备设为 gpu，用途为 training、finetune、inference 或 evaluation。单卡脚本必须真正使用 CUDA 并向标准输出打印含 metrics 数值字典的 JSON。只读输入仍使用研序登记的数据集和权重。由于环境隔离，任意 Windows 路径和任意 Conda 环境不能直接作为执行器输入。

| 参数 | 说明 |
|---|---|
| hours | 单项预估卡小时。超过本机验证规模时生成交接记录 |
| gpu_budget、seconds_budget | 本轮 GPU 小时及秒数，两者取小。省略 gpu_budget 时使用秒数预算 |
| timeout | 单任务秒数，实际执行还受本轮余额和 Idea 剩余额度约束 |
| memory_mib | 显存估计，缺省 4096 MiB。保留额外 1024 MiB 余量，限制 PyTorch 分配器，不是驱动级显存分区 |
| checkpoint_mib | 单文件限制，默认 128 MiB，上限 4096 MiB |

只对新提交的受管任务生效。任务预占和派发共用数据库事务；实际占卡时间按 GPU 隔离进程墙钟时间向上取整到秒，包含 CUDA 初始化和退出，不含排队和输入核验。总额度每 Idea 8 GPU 小时，失败和取消也计实际用量。操作系统调度或驱动异常可能延迟退出，超过时限按实计量。其他软件和自行启动的训练不在受管范围内。研序不终止外部进程。

显卡在任务结束前不轮换。先核实上一个进程组退出、本账户的 WSL 设备句柄以及显存回落，再优先调度等待最久的其他可运行 Idea。多项目共享这张卡。无法判断释放时保持阻塞，等待复核。外部 Windows GPU 作业可能与本机共享设备。多物理卡尚未实机验收。

## 检查点与有限续训

训练脚本应主动保存最佳状态到 YANXU_CHECKPOINT（best.pt），并根据 YANXU_SAVE_AT 和 YANXU_DEADLINE 两个 Unix 秒时间戳预留保存和退出时间。停止时限由独立监护进程强制执行。暂停、异常和硬停止只能保留已写入的文件。要续训时，脚本应从 YANXU_RESUME 指向的已核验只读文件恢复模型及优化器等状态。没有该变量时正常启动。

需要研序评估短程续训的训练须预先在 evidence_policy 中指定 window、delta、metric、higher。脚本将验证记录写至 YANXU_HISTORY（history.json），包含 history 数组、best_checkpoint、answered、extra、gap、benefit、stop。每个检查点包含训练 loss 数值 train、验证 loss 数值 val、预设指标字段、与当前轮次一致的 protocol、split 为 validation，以及唯一字符串 checkpoint。最近三个连续窗口需满足验证改善超过波动等条件，最好检查点需匹配。额外卡小时只用于指定续训，审批前释放设备，审批后重新排队。证据缺失或目标已达均不自动续训。独立测试集不参与判断。

## 本机验收与启用

先安装研序，在 WSL 用户主目录中准备可信的独立 Python 3.10 环境和 CUDA 版 PyTorch。只读挂载该环境的 Python 可执行文件与 lib 目录，不能包含私人配置或凭据。环境路径填入 local.json 的 gpu_runtime 字段，例如 ~/miniconda3/envs/yanxu-gpu。

确认同意使用本机显卡，等待其他 GPU 工作结束后，在 Ubuntu 工程目录运行下面的隔离测试。

~~~bash
python3 -EsB -m tests.gpu_live --run-rtx-test
~~~

只有本机测试成功并输出 PASS 后，才将本次生成的 outputs/gpu-live.json 中的 profile 值写入 local.json 的 gpu_key。保持 autonomous 为 true。确认工作区空闲后重启服务，并在看板核对状态。默认配置不携带任何机器的设备标记。

关闭自动执行时，先暂停项目并确认显卡已释放，再移除 gpu_key 并重启。设备、驱动或运行环境变化后需复测。详见[发布验收](验收记录.md)。
