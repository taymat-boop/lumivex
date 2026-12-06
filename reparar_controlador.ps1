# Restarts the Alienware lighting controller (USB VID 187C) when it stops answering, without rebooting the PC.
# First run: Windows asks for administrator permission ONCE to register a small scheduled task ("Lumivex Reparar controlador").
# That task only restarts the USB device (fixed command, stored by Windows, not in this folder). After that, repairs need no prompt.
param([switch]$InstallOnly, [string]$TaskUser = "")
$TaskName = "Lumivex Reparar controlador"
$Vid = "187C"
$d = $PSScriptRoot
. "$d\_lumivex.ps1"

$TaskDesc = "Lumivex v2: restarts the Alienware lighting USB controller on demand."
function Test-Task { $t = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue; return [bool]($t -and $t.Description -eq $TaskDesc) }

if ($InstallOnly) {
    # runs elevated: registers the on-demand task for the calling user
    # the result (EXIT=code per device) goes to repair_last.txt so Lumivex can tell the user if Windows needs a reboot
    $cmd = '$o = ''__OUT__''; Set-Content $o ''START''; ' +
           'Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like ''USB\VID___VID__*'' -and $_.InstanceId -notlike ''*&MI_*'' } | ' +
           'ForEach-Object { pnputil /restart-device $_.InstanceId | Out-Null; Add-Content $o (''EXIT='' + $LASTEXITCODE) }; Add-Content $o ''END'''
    $cmd = $cmd.Replace('__OUT__', "$DataDir\repair_last.txt").Replace('__VID__', $Vid)
    $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
    $act = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -EncodedCommand $enc"
    if (-not $TaskUser) { $TaskUser = "$env:USERDOMAIN\$env:USERNAME" }
    $pr = New-ScheduledTaskPrincipal -UserId $TaskUser -LogonType Interactive -RunLevel Highest
    $se = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 2)
    Register-ScheduledTask -TaskName $TaskName -Action $act -Principal $pr -Settings $se -Force -Description $TaskDesc | Out-Null
    "Task registered."
    return
}

if (-not (Test-Task)) {
    $me = "$env:USERDOMAIN\$env:USERNAME"
    try {
        Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-InstallOnly', '-TaskUser', "`"$me`""
    } catch { "Permission was not granted." ; return }
    if (-not (Test-Task)) { "The repair task could not be created." ; return }
}

& "$d\stop.ps1"
Start-ScheduledTask -TaskName $TaskName
Start-Sleep -Seconds 2
$t = 0
while ((Get-ScheduledTask -TaskName $TaskName).State -eq "Running" -and $t -lt 40) { Start-Sleep -Milliseconds 500; $t++ }
Start-Sleep -Seconds 4
& "$d\start.ps1"
"Done."
