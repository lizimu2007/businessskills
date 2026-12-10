@echo off
cd /d "%~dp0"
if not exist "release\AICommerceStudio.exe" (
  echo.
  echo  [ERROR] release\AICommerceStudio.exe not found.
  echo  Build it first:
  echo    powershell -ExecutionPolicy Bypass -File scripts\build-exe.ps1
  echo.
  pause
  exit /b 1
)
start "" "release\AICommerceStudio.exe"
