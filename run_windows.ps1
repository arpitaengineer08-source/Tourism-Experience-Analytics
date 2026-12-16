# One-click setup + launch for Windows PowerShell. Run:  powershell -ExecutionPolicy Bypass -File .\run_windows.ps1
Set-Location -Path $PSScriptRoot
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Write-Error "Python 3.9+ not found on PATH."; exit 1 }
python scripts/setup_and_run.py @args
