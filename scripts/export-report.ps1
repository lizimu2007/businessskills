# Export docs/research-report.md to docs/research-report.pdf and copy it to the Desktop.
# Requires backend venv + frontend node_modules + Chrome/Edge.
param(
    [string]$OutputPath = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root "backend\.venv\Scripts\python.exe"
$Report = Join-Path $Root "docs\research-report.md"
$Html = Join-Path $Root "build\research-report.html"
$Pdf = Join-Path $Root "docs\research-report.pdf"

if ([string]::IsNullOrWhiteSpace($OutputPath)) {
    # Build the Chinese filename from code points so the script works regardless
    # of the Windows PowerShell source-file encoding.
    $reportName = "AI Commerce Studio " + [char]0x7814 + [char]0x7A76 + [char]0x62A5 + [char]0x544A + ".pdf"
    $OutputPath = Join-Path ([Environment]::GetFolderPath('Desktop')) $reportName
}

if (-not (Test-Path $Python)) {
    throw "Backend venv missing. Run .\scripts\setup.ps1 first."
}
& $Python -m pip install -q -r (Join-Path $Root "requirements-docs.txt")
& $Python (Join-Path $Root "scripts\build_report_html.py") --md $Report --out $Html
if ($LASTEXITCODE -ne 0) { throw "HTML build failed" }

Push-Location (Join-Path $Root "frontend")
try {
    node scripts\print-report-pdf.mjs $Html $Pdf
    if ($LASTEXITCODE -ne 0) { throw "PDF print failed" }
} finally {
    Pop-Location
}

$parent = Split-Path -Parent $OutputPath
if ($parent) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
Copy-Item -Path $Pdf -Destination $OutputPath -Force

$item = Get-Item $OutputPath
$bytes = [System.IO.File]::ReadAllBytes($OutputPath)
if ($bytes.Length -lt 5 -or [Text.Encoding]::ASCII.GetString($bytes[0..4]) -ne '%PDF-') {
    throw "Exported file is not a PDF"
}
Write-Host ""
Write-Host "PDF exported successfully:" -ForegroundColor Green
Write-Host "  $($item.FullName)"
Write-Host "  $([math]::Round($item.Length / 1MB, 2)) MB"
