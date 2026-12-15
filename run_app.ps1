$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path .\.venv\Scripts\python.exe) -or !(Test-Path .\frontend\node_modules)) {
    throw "Complete README_MEMBER4.md setup first."
}
Start-Process powershell.exe -WorkingDirectory $PSScriptRoot -ArgumentList '-NoExit','-File','backend\start.ps1'
& .\frontend\start.ps1
