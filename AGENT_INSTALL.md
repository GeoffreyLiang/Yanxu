# Agent installation guide for Yanxu v0.6.0

## Windows native

1. Clone the release into a fresh directory. Preserve any existing local.json, data and T3 sessions. A running WSL scheduler must never share production data with a native instance.
2. Check for Windows x64, Python 3.13, Git for Windows and the Python packages pywin32, psutil and websocket-client in the interpreter environment. The host runs with -E -s. The built dashboard is included.
3. Use a dedicated scientific Python distribution with python.exe, DLLs and Lib/site-packages at its root. A clean Conda prefix containing NumPy, SciPy and Open3D is suitable. The installer copies it. Avoid personal environments containing credentials, project files or junctions. For GPU support add -GpuPrefix with a dedicated CUDA PyTorch distribution. GPU execution remains disabled pending user consent and local hardware verification.
4. Start Windows T3 Code 0.1.17 with Workflows enabled. Choose a Codex model available to the user with -Model. The first native service start backs up T3 settings and adds the yanxu MCP entry and workflow. Automatic wakes after activation may incur model costs without a daily cap. For dashboard-only evaluation, add -Standalone to both installer commands. Choose a fresh -DataDir outside the repository on a local NTFS drive. The default is %LOCALAPPDATA%\YanxuNative. Localhost access is for a trusted personal computer.
5. Replace the example prefix with the real path. Add -T3Exe if detection fails.

~~~powershell
git clone --branch v0.6.0 --depth 1 https://github.com/GeoffreyLiang/Yanxu.git
Set-Location -LiteralPath .\Yanxu
.\install-windows.ps1 -CheckOnly -CpuPrefix 'C:\Research\cpu'
.\install-windows.ps1 -CpuPrefix 'C:\Research\cpu' -Start
.\ops\research.ps1 -Action status
.\ops\research.ps1 -Action verify
$port = (Get-Content .\local.json -Raw -Encoding UTF8 | ConvertFrom-Json).port
Invoke-RestMethod "http://localhost:$port/health" | Select-Object ok,product,version,platform
~~~

6. Verify version 0.6.0 and platform windows. Report the data directory, URL and T3 status. Use the [native guide](docs/Windows原生版.md) for migration, phone approvals and GPU acceptance. Do not create real projects, send messages or call paid models as installation tests. Keep configuration, backups and GPU fingerprints private.
7. On later starts use .\ops\research.ps1 -Action serve -NoBrowser. Automatic login startup is optional and is not installed automatically.

## WSL compatibility

Install on the user's Windows x64 computer. Use the existing T3 Code 0.1.17 x64 installation and an ordinary WSL Ubuntu user. Keep personal Windows T3 settings and existing conversations intact.

### Fresh WSL installation

1. Clone the tagged release into an unused directory. Read the installer and local.example.json before execution.

~~~powershell
git clone --branch v0.6.0 --depth 1 https://github.com/GeoffreyLiang/Yanxu.git
Set-Location -LiteralPath .\Yanxu
.\install.ps1 -CheckOnly
~~~

2. Check for Windows Python 3, WSL x86-64 Python 3.12+, Git, Node.js with ws, bubblewrap with working namespaces, T3 Code and available loopback ports. Pass -T3Exe with the full Windows path if detection fails. Use -Distro to select the WSL distribution. Report missing prerequisites before modifying system settings or installing dependencies.
3. Use -Localhost only on a trusted personal computer. This option allows a browser on the machine to open the dashboard without a login link. Omit it for ticket-only access. Keep the same parameters for preflight and installation.

~~~powershell
.\install.ps1 -Localhost -Start
~~~

4. The online installer fetches a pinned Codex CLI package. For offline setup, use the verified Linux binaries codex and codex-code-mode-host from one directory. Replace the example path.

~~~powershell
.\install.ps1 -Offline -CodexBin '/home/user/verified-tools' -Localhost -Start
~~~

5. Verify the service status and both health endpoints. Read actual ports from the generated local.json. Never print credentials or the entire configuration.

~~~powershell
.\ops\research.ps1 -Action status
$cfg = Get-Content -LiteralPath .\local.json -Raw -Encoding UTF8 | ConvertFrom-Json
Invoke-RestMethod "http://127.0.0.1:$($cfg.port)/health" | Select-Object ok,product,version
Invoke-RestMethod "http://127.0.0.1:$($cfg.t3_port)/.well-known/t3/environment" | Select-Object serverVersion,orchestrationProtocolVersion
~~~

Expect research-hub 0.6.0 with ok true and T3 0.1.17 with protocol 2. For ticket-only mode use .\ops\research.ps1 -Action open. Report the URL, versions, data and test roots, optional features and any failed checks. Do not include login or pairing links in shared messages.

### WSL upgrade from v0.0.2 or v0.5.1

Use the original clone and its existing WSL roots. Check for local changes and back up the data. Avoid interrupting experiments or active model turns. Stop only that Yanxu instance when idle. Fetch the release tag and switch to it without discarding local changes. Then rerun -CheckOnly and -Start. An existing installation retains its stored port, root, desktop, disk and localhost settings. The upgrade saves before-v0.6.0.local.json and defaults autonomous to false for older installations. Keep that backup private. Enable autonomous only when the user wants autonomous CPU execution and model wake-ups. A missing or conflicting installation marker requires investigation. Never delete the old data root.

### Optional WSL integration

- The default WSL data and test roots are ~/research-hub and ~/research-hub-tests. Use separate short paths below the Linux home directory. Do not share roots between installations.
- The service creates a separate WSL T3 workbench. Desktop pairing, model sign-in and Android approvals each require the user's own setup. The installer does not perform these steps.
- New installations enable autonomous CPU verification. Once a model is connected and an Idea is active, automatic wake-ups may incur costs. Yanxu has no daily or stage API spending cap. Explain this before connecting paid services.
- Keep GPU execution disabled until the user opts in to the [hardware test](docs/GPU自动执行.md). Never import another machine's GPU profile or automatically run real research.
- Use .\ops\research.ps1 -Action test for isolated CPU regressions. The source includes the built web dashboard. No Node package installation is required to use it.
