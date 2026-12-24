[CmdletBinding()]
param(
    [string]$Distro = 'Ubuntu',
    [string]$T3Exe,
    [string]$Model = 'gpt-5.5',
    [string]$DataRoot = '~/research-hub',
    [string]$TestRoot = '~/research-hub-tests',
    [ValidateRange(1024,65535)][int]$Port = 18327,
    [ValidateRange(1024,65535)][int]$T3Port = 18329,
    [string]$CodexBin,
    [switch]$Offline,
    [switch]$CheckOnly,
    [switch]$Localhost,
    [switch]$Start
)
$ErrorActionPreference = 'Stop'
$OutputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$profileFile = Join-Path $PSScriptRoot 'local.json'
function Find-YanxuT3 {
    $candidates = @()
    $key = 'Registry::HKEY_CURRENT_USER\Software\Classes\t3code\shell\open\command'
    if (Test-Path -LiteralPath $key) {
        $raw = (Get-Item -LiteralPath $key).GetValue('')
        if ($raw -match '^"([^"]+\.exe)"') { $candidates += $Matches[1] }
    }
    $candidates += @(Get-Process -Name 'T3 Code (Beta)','T3 Code' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Path -Unique)
    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path -LiteralPath $candidate -PathType Leaf)) { return $candidate }
    }
    throw 'T3 Code not found. Supply -T3Exe with the full Windows path to T3 Code 0.1.17 x64.'
}

if (Test-Path -LiteralPath $profileFile) {
    $profileData = Get-Content -LiteralPath $profileFile -Encoding UTF8 -Raw | ConvertFrom-Json
    if ($profileData.installer -notin @('0.0.2','0.5.1','0.6.0')) { throw 'Existing local.json belongs to another installation. No changes made.' }
    $Distro = $profileData.distro
    $Port = $profileData.port
    $T3Port = $profileData.t3_port
    $T3Exe = $profileData.t3_exe
    Write-Output 'Retaining existing local.json. Initial setup options do not override it.'
}
if (-not $T3Exe) { $T3Exe = Find-YanxuT3 }
$t3 = Get-Item -LiteralPath $T3Exe
if ($t3.VersionInfo.FileVersion -notmatch '^0\.1\.17(\.0)?$') { throw 'Expected T3 Code 0.1.17 x64.' }
$windowsPython = Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $windowsPython) { throw 'Windows Python 3 is required for host load and volume checks.' }
function Convert-ToWslPathValue([string]$Value) {
    if ($Value -match '^[A-Za-z]:[\\/]') {
        return [string](& wsl.exe -d $Distro --exec wslpath -a -u $Value)
    }
    return $Value
}
$DataRoot = Convert-ToWslPathValue $DataRoot
$TestRoot = Convert-ToWslPathValue $TestRoot
$settings = @{
    exe = $t3.FullName
    distro = $Distro
    model = $Model
    root = $DataRoot
    lab = $TestRoot
    port = $Port
    web = $T3Port
    python = $windowsPython.Source
    bin = if ($CodexBin) { Convert-ToWslPathValue $CodexBin } else { $null }
    offline = $Offline.IsPresent
    check = $CheckOnly.IsPresent
    localhost = $Localhost.IsPresent
}
$payload = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($settings | ConvertTo-Json -Compress)))
Push-Location -LiteralPath $PSScriptRoot
try {
    $report = & wsl.exe -d $Distro --exec python3 -EsB -m ops.install $payload
    $code = $LASTEXITCODE
    $report | Write-Output
    if ($code -ne 0) { throw "WSL installation failed (exit $code). See AGENT_INSTALL.md." }
    if ($CheckOnly) { return }
    if (-not ($report -contains 'YANXU_RUNNING')) {
        foreach ($p in @($Port, $T3Port)) {
            if (Get-NetTCPConnection -State Listen -LocalPort $p -ErrorAction SilentlyContinue) {
                throw "Windows port $p is already in use. Do not stop unrelated processes."
            }
        }
    }
    if (-not $Start) { Write-Output 'Use .\ops\research.ps1 -Action serve to start Yanxu.'; return }
    if (-not ($report -contains 'YANXU_RUNNING')) {
        $scriptFile = Join-Path $PSScriptRoot 'ops\research.ps1'
        $proc = Start-Process -FilePath 'powershell.exe' -WindowStyle Hidden -PassThru -WorkingDirectory $PSScriptRoot -ArgumentList ('-NoProfile -NonInteractive -File "' + $scriptFile + '" -Action serve -NoBrowser')
    }
    for ($i=0; $i -lt 60; $i++) {
        if ($proc -and $proc.HasExited) { throw 'Startup failed. Run .\ops\research.ps1 -Action serve -NoBrowser in this terminal to diagnose.' }
        try {
            $hub = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 2
            $envInfo = Invoke-RestMethod -Uri "http://127.0.0.1:$T3Port/.well-known/t3/environment" -TimeoutSec 2
            if ($hub.ok -and $hub.product -eq 'research-hub' -and $hub.version -eq '0.6.0' -and $envInfo.serverVersion -eq '0.1.17' -and $envInfo.orchestrationProtocolVersion -eq 2) {
                Write-Output 'YANXU_HEALTHY 0.6.0 / T3 0.1.17. Desktop pairing and provider sign-in are separate.'
                $cfg = Get-Content -LiteralPath $profileFile -Encoding UTF8 -Raw | ConvertFrom-Json
                if ($cfg.localhost -eq $true) { Write-Output "http://localhost:$Port/" }
                else { Write-Output 'Open via .\ops\research.ps1 -Action open' }
                return
            }
        } catch {}
        Start-Sleep -Seconds 1
    }
    throw 'Health check timed out. Check the WSL status and loopback forwarding.'
} finally {
    Pop-Location
}
