# Start the packaged desktop-style app (release\AICommerceStudio.exe).
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Exe = Join-Path $Root "release\AICommerceStudio.exe"
if (-not (Test-Path $Exe)) {
    throw "release\AICommerceStudio.exe not found. Build it with .\scripts\build-exe.ps1"
}
Write-Host "Starting AI Commerce Studio..." -ForegroundColor Cyan
& $Exe
