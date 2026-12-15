# Optional local scheduling, run once after installing the Python environment.
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Install backend requirements in .venv first.' }
$action = New-ScheduledTaskAction -Execute $python -Argument '-B market_intelligence\src\live_prices.py' -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Daily -At '23:45'
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 15)
Register-ScheduledTask -TaskName 'MandiMind Daily Prices' -Action $action -Trigger $trigger -Settings $settings -Description 'Update local MandiMind master CSV from the Render feed.'
