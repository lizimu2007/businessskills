# Build the standalone Windows app: release\AICommerceStudio.exe
# Requires the backend venv and frontend node_modules to be installed first.
param(
    [switch]$SkipFrontendBuild
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Backend venv missing. Run .\scripts\setup.ps1 first."
}

if (-not $SkipFrontendBuild) {
    Write-Host "Building frontend..." -ForegroundColor Cyan
    Push-Location $Frontend
    try {
        npm run build
        if ($LASTEXITCODE -ne 0) { throw "Frontend build failed" }
    } finally {
        Pop-Location
    }
}

$Dist = Join-Path $Frontend "dist"
$Index = Join-Path $Dist "index.html"
if (-not (Test-Path $Index)) {
    throw "frontend/dist/index.html not found. Build the frontend first."
}

$PyInstaller = Join-Path $Backend ".venv\Scripts\pyinstaller.exe"
if (-not (Test-Path $PyInstaller)) {
    Write-Host "Installing build dependency (PyInstaller)..." -ForegroundColor Cyan
    & $Python -m pip install -r (Join-Path $Backend "requirements-build.txt")
}

$Icon = Join-Path $Backend "assets\app.ico"
$Release = Join-Path $Root "release"
$Work = Join-Path $Root "build\pyinstaller"
$Spec = Join-Path $Root "build"

Write-Host "Packaging standalone executable..." -ForegroundColor Cyan
Push-Location $Backend
try {
    $arguments = @(
        "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile",
        "--name", "AICommerceStudio",
        "--icon", $Icon,
        "--add-data", "$Dist;frontend_dist",
        "--collect-submodules", "uvicorn",
        "--collect-submodules", "fastapi",
        "--collect-submodules", "starlette",
        "--collect-submodules", "sqlalchemy",
        "--collect-submodules", "jsonschema",
        "--collect-submodules", "anyio",
        "--collect-submodules", "httpx",
        "--hidden-import", "sqlalchemy.dialects.sqlite",
        "--hidden-import", "uvicorn.logging",
        "--hidden-import", "uvicorn.loops.auto",
        "--hidden-import", "uvicorn.protocols.http.auto",
        "--hidden-import", "uvicorn.protocols.websockets.auto",
        "--hidden-import", "uvicorn.lifespan.on",
        "--distpath", $Release,
        "--workpath", $Work,
        "--specpath", $Spec,
        "run_app.py"
    )
    & $Python @arguments
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
} finally {
    Pop-Location
}

$Exe = Join-Path $Release "AICommerceStudio.exe"
if (-not (Test-Path $Exe)) {
    throw "Build finished but $Exe was not created."
}

$GuideSource = Join-Path $Root "docs\packaged-app.md"
$GuideTarget = Join-Path $Release "README.txt"
Copy-Item -Path $GuideSource -Destination $GuideTarget -Force

$Zip = Join-Path $Release "AICommerceStudio-portable.zip"
if (Test-Path $Zip) { Remove-Item $Zip -Force }
Compress-Archive -Path $Exe, $GuideTarget -DestinationPath $Zip -CompressionLevel Optimal

$size = [math]::Round((Get-Item $Exe).Length / 1MB, 1)
$zipSize = [math]::Round((Get-Item $Zip).Length / 1MB, 1)
Write-Host ""
Write-Host "Build complete:" -ForegroundColor Green
Write-Host "  $Exe ($size MB)"
Write-Host "  $Zip ($zipSize MB)"
Write-Host "Double-click the exe, or run .\scripts\start-app.ps1"
