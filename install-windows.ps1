[CmdletBinding()]
param(
  [string]$DataDir = (Join-Path $env:LOCALAPPDATA 'YanxuNative'),
  [string]$Python = 'python.exe',
  [string]$CpuPrefix,
  [string]$GpuPrefix,
  [string]$T3Exe,
  [string]$Model = 'gpt-5.5',
  [ValidateRange(1024,65535)][int]$Port = 18327,
  [switch]$CheckOnly, [switch]$Start, [switch]$Standalone, [switch]$ForMigration
)
$ErrorActionPreference = 'Stop'
$OutputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$interpreter = (Get-Command $Python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
if (-not $T3Exe -and -not $Standalone) {
    $T3Exe = Get-Process -Name 'T3 Code (Beta)','T3 Code' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Path -Unique | Select-Object -First 1
}
if ($T3Exe) {
    $t3 = Get-Item -LiteralPath $T3Exe
    if ($t3.VersionInfo.ProductVersion -notmatch '^0\.1\.17(\.0)?$') { throw 'Expected T3 Code 0.1.17' }
    $T3Exe = $t3.FullName
}
if ($ForMigration -and ($Start -or $Standalone)) { throw 'Migration requires T3 and an offline target.' }
$arguments = @('-B','-E','-s','-X','utf8','-m','ops.install_windows','--directory',[IO.Path]::GetFullPath($DataDir),'--port',$Port,'--model',$Model)
if ($CpuPrefix) { $arguments += @('--cpu',[IO.Path]::GetFullPath($CpuPrefix)) }
if ($GpuPrefix) { $arguments += @('--gpu',[IO.Path]::GetFullPath($GpuPrefix)) }
if ($T3Exe) { $arguments += @('--t3',$T3Exe) }
if ($Standalone) { $arguments += '--standalone' }
if ($ForMigration) { $arguments += '--migration' }
if ($CheckOnly) { $arguments += '--check' }
Push-Location -LiteralPath $PSScriptRoot
try {
    & $interpreter @arguments
    if ($LASTEXITCODE -ne 0) { throw 'Yanxu preflight or installation failed.' }
    if ($Start -and -not $CheckOnly) {
        & (Join-Path $PSScriptRoot 'ops\research.ps1') -Action open
    }
} finally { Pop-Location }
