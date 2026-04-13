# NetApp SSH Emulator - Restart Script
# Run this as Administrator

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "NetApp SSH Emulator - Restart Script" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Cyan

# Check if running as Administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host "[ERROR] This script must be run as Administrator!" -ForegroundColor Red
    Write-Host "Right-click PowerShell and select 'Run as Administrator'" -ForegroundColor Yellow
    Write-Host ""
    pause
    exit 1
}

Write-Host "[1/3] Checking for existing server on port 22..." -ForegroundColor Yellow

$process = Get-Process python -ErrorAction SilentlyContinue | Where-Object {
    (Get-NetTCPConnection -OwningProcess $_.Id -LocalPort 22 -ErrorAction SilentlyContinue)
}

if ($process) {
    Write-Host "      Found server (PID: $($process.Id))" -ForegroundColor Cyan
    Write-Host "[2/3] Stopping existing server..." -ForegroundColor Yellow
    Stop-Process -Id $process.Id -Force
    Start-Sleep -Seconds 2
    Write-Host "      Server stopped successfully" -ForegroundColor Green
} else {
    Write-Host "      No server running on port 22" -ForegroundColor Cyan
    Write-Host "[2/3] Skipping stop step..." -ForegroundColor Yellow
}

Write-Host "[3/3] Starting NetApp SSH Emulator..." -ForegroundColor Yellow
Write-Host ""

# Navigate to script directory
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

# Start the server (try py first, fallback to python)
if (Get-Command py -ErrorAction SilentlyContinue) {
    py netapp.py
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    python netapp.py
} else {
    Write-Host "[ERROR] Python not found! Please install Python." -ForegroundColor Red
    pause
    exit 1
}

