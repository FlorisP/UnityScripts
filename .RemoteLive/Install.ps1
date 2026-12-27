$ErrorActionPreference='Stop'
$runtime=Join-Path $env:LOCALAPPDATA 'RemoteLive'
$python=Join-Path $runtime 'env/Scripts/pythonw.exe'
if(!(Test-Path $python) -or !(Test-Path "$runtime/RemoteLive.exe")){throw 'Run Setup.ps1 first'}
$user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$action=New-ScheduledTaskAction -Execute $python -Argument '-u private.py' -WorkingDirectory $PSScriptRoot
$trigger=New-ScheduledTaskTrigger -AtLogOn -User $user
$settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
$principal=New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName RemoteLive -Action $action -Trigger $trigger -Settings $settings -Principal $principal | Select-Object TaskName,State
