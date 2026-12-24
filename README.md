# 研序 · Yanxu v0.6.0

研序把本地科研项目、Idea 主会话、实验调度和审批看板接入 T3 Code。**Windows 原生运行无需 WSL**。仓库包含预构建网页，原有 WSL 安装入口继续保留。

[Agent 安装手册](AGENT_INSTALL.md) · [Windows 使用与迁移](docs/Windows原生版.md) · [版本记录](CHANGELOG.md) · [GPU 调度](docs/GPU自动执行.md)

## 一句话交给 Agent

> 请从 https://github.com/GeoffreyLiang/Yanxu 安装 v0.6.0 Windows 原生版。先读 AGENT_INSTALL.md，检查依赖，使用独立数据目录和专用 CPU 科研环境。保留 T3 会话和模型设置，安装后验证本机看板。不要导入真实研究数据、发起付费对话或自动启用 GPU。

## 主要功能

- 每个项目一个总管，每个已激活的 Idea 一个主会话。Agent 可以在独立目录中编辑代码、查看差异、登记版本和读取交接记录。
- 方向内实验与修复可以自动排队。改变方向、重要清理、权限扩大和有限续训需要研究者决定。桌面、网页与已配对手机共用审批记录。
- Windows 受管实验使用 AppContainer 和 Job Objects。原始数据按登记内容暂存为只读输入，CPU 和内存按整机 80% 阈值限制新派发。
- 单卡轻量推理和评估最多三项并发，训练、微调和续训独占。每个 Idea 累计 8 GPU 小时，同卡重叠时段合并计量。

## Windows 快速开始

需要 Windows x64、Python 3.13、pywin32、psutil、websocket-client、Git 和专用科研 Python 目录。桌面接入使用已开启 Workflows 的 T3 Code 0.1.17。将下方示例路径换成本机独立环境根目录。

~~~powershell
.\install-windows.ps1 -CheckOnly -CpuPrefix 'C:\Research\cpu'
.\install-windows.ps1 -CpuPrefix 'C:\Research\cpu' -Start
~~~

仅试用看板可以在两条命令中加入 -Standalone。默认入口为 [localhost:18327](http://localhost:18327)。本机直达仅适合可信个人电脑。连接模型后自动唤醒可能产生费用，首次安装保持 GPU 关闭。

## 兼容版本

install.ps1 保留 WSL 安装流程。旧版 [操作与恢复](docs/操作与恢复.md)、[接口](docs/接口与隔离边界.md) 和 [验证记录](docs/验收记录.md) 描述原有 WSL 环境。原生安装与迁移请参阅 [Windows 原生版说明](docs/Windows原生版.md)。
