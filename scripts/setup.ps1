# Install backend + frontend dependencies on Windows (PowerShell 5.1+ or pwsh 7+).
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "AI Commerce Studio · setup" -ForegroundColor Cyan

$venvPython = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        & py -3.11 -m venv (Join-Path $Root "backend\.venv") 2>$null
    }
    if (-not (Test-Path $venvPython)) {
        $python = Get-Command python -ErrorAction SilentlyContinue
        if (-not $python) {
            throw "Python 3.11+ not found. Install from https://www.python.org/downloads/ and re-run."
        }
        & python -m venv (Join-Path $Root "backend\.venv")
    }
}

& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r (Join-Path $Root "backend\requirements.txt")

Push-Location (Join-Path $Root "frontend")
try {
    npm install
} finally {
    Pop-Location
}

$envFile = Join-Path $Root ".env"
if (-not (Test-Path $envFile)) {
    Copy-Item (Join-Path $Root ".env.example") $envFile
    Write-Host "Created .env from .env.example (Mock mode, no API key needed)." -ForegroundColor Green
}

Write-Host ""
Write-Host "Setup complete. Start both apps with:" -ForegroundColor Green
Write-Host "  .\scripts\start-all.ps1"
