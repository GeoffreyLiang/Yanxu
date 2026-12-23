[CmdletBinding()]
param(
    [ValidateSet('serve','open','init','doctor','status','stop','verify','backup','restore','test','demo','evidence','play','end-play')]
    [string]$Action = 'serve',
    [string]$Archive = '',
    [string]$Sha256 = '',
    [string]$Destination = '',
    [string]$ProfilePath = '',
    [switch]$NoBrowser,
    [switch]$Knowledge
)
$ErrorActionPreference = 'Stop'
$OutputEncoding = [Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$source = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if (-not $ProfilePath) { $ProfilePath = Join-Path $source 'local.json' }
if (-not (Test-Path -LiteralPath $ProfilePath -PathType Leaf)) { throw '请先运行 install.ps1 准备本地配置。' }
$config = Get-Content -LiteralPath $ProfilePath -Encoding UTF8 -Raw | ConvertFrom-Json
$useLocalhost = $config.localhost -is [bool] -and $config.localhost
if (-not $config.distro -or -not $config.root -or ($config.budget_mib -ne 'auto' -and [int]$config.budget_mib -lt 16)) { throw '发行版、数据根或容量未设置。' }
if ($config.root -notmatch '^(/home/|~/)' -or $config.root -match '(^|/)\.\.(/|$)') { throw '数据根应位于 WSL 普通用户的主目录中。' }
# PowerShell 7.7 会把传给原生命令的 ~/ 展开为 Windows 用户目录。
# 在调用前使用目标发行版的 HOME，避免误读其他位置或在项目内创建数据根。
if ($PSVersionTable.PSVersion.Major -ge 7 -and ($config.root -like '~/*' -or $config.test_root -like '~/*')) {
    $linuxHome = [string](& wsl.exe -d $config.distro --exec /usr/bin/printenv HOME)
    if ($LASTEXITCODE -ne 0 -or $linuxHome -notmatch '^/home/[^/]+$') { throw '无法核实 WSL 普通用户目录。' }
    if ($config.root -like '~/*') { $config.root = $linuxHome + $config.root.Substring(1) }
    if ($config.test_root -like '~/*') { $config.test_root = $linuxHome + $config.test_root.Substring(1) }
}
$launchArgs = @('-d',[string]$config.distro,'--exec','python3','-E','-s','-B')
Push-Location -LiteralPath $source
try {
    if ($Action -in 'play','end-play') {
        $mode = if ($Action -eq 'play') { 'serve' } else { 'stop' }
        $launchArgs += @('experience.py',$mode,'--test-root',[string]$config.test_root,'--root',[string]$config.root,'--budget-mib',[string]$config.budget_mib)
    } elseif ($Action -in 'test','demo','evidence') {
        if (-not $config.test_root -or $config.test_root -eq $config.root) { throw '请先指定独立的测试根目录。' }
        $launchArgs += @('accept.py',$Action,'--test-root',[string]$config.test_root,'--root',[string]$config.root,'--budget-mib',[string]$config.budget_mib)
    } else {
        $launchArgs += @('research.py',$Action,'--root',[string]$config.root,'--budget-mib',[string]$config.budget_mib,'--port',[string]$config.port)
        if ($Action -eq 'serve') {
            if ($config.autonomous -eq $true) {
                $launchArgs += '--autonomous'
                if ($config.gpu_key -match '^[a-f0-9]{64}$') {
                    $launchArgs += @('--gpu-key', [string]$config.gpu_key)
                }
            }
            if ($useLocalhost) { $launchArgs += '--localhost' }
            if ($config.desktop -is [bool] -and $config.desktop) { $launchArgs += '--desktop' }
            $webPort = if ($config.t3_port) { [int]$config.t3_port } else { 18329 }
            $launchArgs += @('--t3-port',[string]$webPort)
            if ($config.t3_archive) { $launchArgs += @('--t3-archive',[string]$config.t3_archive) }
        }
        if ($config.test_root) { $launchArgs += @('--test-root',[string]$config.test_root) }
        if ($Knowledge) { $launchArgs += '--knowledge' }
        if ($Action -eq 'restore') {
            if (-not $Archive -or -not $Destination -or -not $Sha256) { throw '恢复需要 -Archive -Sha256 -Destination。只可指定新的隔离位置。' }
            $launchArgs += @('--archive',$Archive,'--sha256',$Sha256,'--destination',$Destination)
        }
    }
    if ($null -ne $config.reserve_mib) { $launchArgs += @('--reserve-mib',[string]$config.reserve_mib) }
    # 登录启动的服务在 WSL 异常退出时短暂退避。正常停止、手动入口和演练不重试。
    $attempt = 0
    $delays = @(3, 10, 30)
    do {
        $since = [DateTime]::UtcNow
        & wsl.exe @launchArgs | ForEach-Object {
            $line = [string]$_
            if ($line.StartsWith('OPEN http://127.0.0.1:')) {
                $link = $line.Substring(5).Trim()
                if ($link -notmatch '^http://127\.0\.0\.1:[0-9]{1,5}/#login=[a-zA-Z0-9_-]+$') { throw '本机登录链接无效。' }
                if ($NoBrowser) { Write-Output '服务已启动。' }
                elseif ($useLocalhost -and $Action -in 'serve','open') {
                    Start-Process -FilePath ("http://localhost:{0}/" -f [int]$config.port)
                }
                else { Start-Process -FilePath $link }
            } else {
                Write-Output $line
            }
        }
        $result = $LASTEXITCODE
        if ($result -eq 0 -or $Action -ne 'serve' -or -not $NoBrowser) { break }
        if (([DateTime]::UtcNow - $since).TotalMinutes -ge 5) { $attempt = 0 }
        if ($attempt -ge $delays.Count) { break }
        Start-Sleep -Seconds $delays[$attempt]
        $attempt++
    } while ($true)
    if ($result -ne 0) { throw "研究服务退出码 $result。请查看上方提示或运行诊断。" }
} finally {
    Pop-Location
}
