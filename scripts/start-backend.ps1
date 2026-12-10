# Start the FastAPI backend on http://127.0.0.1:8000
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Backend venv missing. Run .\scripts\setup.ps1 first."
}
Push-Location (Join-Path $Root "backend")
try {
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
} finally {
    Pop-Location
}
