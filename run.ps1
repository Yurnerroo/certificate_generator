<#
.SYNOPSIS
    Sets up (if needed) and starts the Certificate Generator locally.

    No pre-installed Python is required: a private copy of "uv" (a small,
    self-contained Python manager) is downloaded into .uv\ on first run,
    and uv in turn downloads Python and the app's dependencies. Nothing is
    installed system-wide, nothing is added to PATH, no admin rights needed.

    run.bat simply calls this script. You can also right-click this file and
    choose "Run with PowerShell", or run from a PowerShell window:
        powershell -ExecutionPolicy Bypass -File run.ps1
#>

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$UvVersion = "0.11.32"
$PyVersion = "3.12"
$ToolsDir = Join-Path $PSScriptRoot ".uv"
$Uv = Join-Path $ToolsDir "bin\uv.exe"
$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

# Keep uv's Python downloads inside this folder, and never use whatever
# Python happens to be on the system (it may be too old, broken, or the
# Microsoft Store placeholder).
$env:UV_PYTHON_INSTALL_DIR = Join-Path $ToolsDir "python"
$env:UV_PYTHON_PREFERENCE = "only-managed"

function Stop-WithMessage($message) {
    Write-Host ""
    Write-Host $message
    Read-Host "Press Enter to close"
    exit 1
}

if (-not (Test-Path $Uv)) {
    # 32-bit PowerShell on 64-bit Windows reports x86 here, with the real
    # architecture in PROCESSOR_ARCHITEW6432.
    $arch = $env:PROCESSOR_ARCHITEW6432
    if (-not $arch) { $arch = $env:PROCESSOR_ARCHITECTURE }
    if ($arch -eq "ARM64") { $target = "aarch64-pc-windows-msvc" } else { $target = "x86_64-pc-windows-msvc" }

    Write-Host "First run: downloading the Python manager (uv $UvVersion, one-time)..."
    $binDir = Join-Path $ToolsDir "bin"
    $tmpDir = Join-Path $ToolsDir "tmp"
    $zipPath = Join-Path $ToolsDir "uv.zip"
    New-Item -ItemType Directory -Force -Path $binDir | Out-Null
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/astral-sh/uv/releases/download/$UvVersion/uv-$target.zip" -OutFile $zipPath
    } catch {
        Stop-WithMessage "Download failed. Check your internet connection and run this script again."
    }
    Expand-Archive -Path $zipPath -DestinationPath $tmpDir -Force
    Get-ChildItem -Path $tmpDir -Recurse -Filter "uv*.exe" | Move-Item -Destination $binDir -Force
    Remove-Item -Recurse -Force $tmpDir, $zipPath -ErrorAction SilentlyContinue
}

if (-not (Test-Path $Python)) {
    Write-Host "Setting up Python $PyVersion (one-time, may take a minute)..."
    Remove-Item -Recurse -Force ".venv" -ErrorAction SilentlyContinue
    & $Uv venv --quiet --python $PyVersion .venv
    if ($LASTEXITCODE -ne 0) {
        Stop-WithMessage "Could not set up Python. Check your internet connection and run this script again."
    }
}

Write-Host "Installing dependencies..."
& $Uv pip install --quiet --python $Python -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Dependency installation failed. Re-running with full output so you can see why:"
    Write-Host ""
    & $Uv pip install --python $Python -r requirements.txt
    Stop-WithMessage "A common cause is no internet access, or a network that blocks pypi.org."
}

Write-Host "Starting Certificate Generator at http://127.0.0.1:8000 ..."
Start-Job -ScriptBlock {
    Start-Sleep -Seconds 2
    Start-Process "http://127.0.0.1:8000"
} | Out-Null

& $Python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
$serverExitCode = $LASTEXITCODE

Write-Host ""
if ($serverExitCode -ne 0) {
    Write-Host "The server stopped with an error (see the messages above)."
    Write-Host "A common cause is another program already using port 8000 - close it and try again."
} else {
    Write-Host "The server has stopped."
}
Read-Host "Press Enter to close"
