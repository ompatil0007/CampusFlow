# Starts the CampusFlow local FastAPI backend and forwards port 8080 to an attached Android phone via ADB.
$ErrorActionPreference = "Continue"

$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
if (Test-Path $adb) {
    Write-Host "Setting up ADB port forwarding (tcp:8080 -> tcp:8080)..." -ForegroundColor Cyan
    & $adb start-server
    & $adb reverse tcp:8080 tcp:8080
    & $adb reverse --list
}

Write-Host "Starting CampusFlow FastAPI backend on http://127.0.0.1:8080 ..." -ForegroundColor Green
Set-Location "$PSScriptRoot\backend"
& "$PSScriptRoot\backend\.venv\Scripts\uvicorn.exe" main:app --host 0.0.0.0 --port 8080
