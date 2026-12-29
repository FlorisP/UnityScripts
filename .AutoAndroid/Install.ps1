param([Parameter(Mandatory)][string[]]$Projects)
$ErrorActionPreference = 'Stop'
$name = 'Unity-AutoAndroid'
$dir = Join-Path $env:LOCALAPPDATA UnityAutoAndroid
$python = 'C:/Floris/Python/Python312'
$task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($task -and ($task.State -ne 'Ready' -or $task.Actions.WorkingDirectory -ne $dir)) {
    throw 'Controleer bestaande Windows-taak'
}
& "$python/python.exe" -I "$PSScriptRoot/install.py" @Projects
if ($LASTEXITCODE) { throw 'Installatie mislukt' }
$action = New-ScheduledTaskAction -Execute "$python/pythonw.exe" -Argument ('-I "' + $dir + '\worker.py"') -WorkingDirectory $dir
$settings = New-ScheduledTaskSettingsSet -MultipleInstances Queue -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 36)
$principal = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $name -Action $action -Settings $settings -Principal $principal -Force
