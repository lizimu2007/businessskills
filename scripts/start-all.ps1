# One-command development start: backend :8000 + frontend :5173.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$backendPython = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $backendPython) -or -not (Test-Path (Join-Path $Root "frontend\node_modules"))) {
    throw "Dependencies missing. Run .\scripts\setup.ps1 first."
}

$shell = (Get-Command pwsh -ErrorAction SilentlyContinue).Source
if (-not $shell) { $shell = (Get-Command powershell).Source }

Start-Process -FilePath $shell -ArgumentList @("-NoExit", "-File", (Join-Path $PSScriptRoot "start-backend.ps1")) -WorkingDirectory $Root
Start-Process -FilePath $shell -ArgumentList @("-NoExit", "-File", (Join-Path $PSScriptRoot "start-frontend.ps1")) -WorkingDirectory $Root

Write-Host "Starting AI Commerce Studio..." -ForegroundColor Cyan
Start-Sleep -Seconds 4
Write-Host "Backend : http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host "Frontend: http://127.0.0.1:5173" -ForegroundColor Green
try {
    $health = Invoke-RestMethod "http://127.0.0.1:8000/api/health" -TimeoutSec 5
    Write-Host ("Backend OK · users={0} products={1} agents={2} runs={3}" -f $health.counts.users, $health.counts.products, $health.counts.agents, $health.counts.runs)
} catch {
    Write-Host "Backend not ready yet; check the backend window for errors." -ForegroundColor Yellow
}
Write-Host "Two new terminal windows were opened. Close them to stop the servers."
