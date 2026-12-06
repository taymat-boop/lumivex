# Lumivex uninstaller: stops the engine and removes everything Lumivex added to Windows.
#   removes: Desktop / Start Menu / Startup shortcuts, old autostart registry entries,
#            and the scheduled task "Lumivex Reparar controlador" (this one asks for administrator permission).
#   keeps:   the program folder and your settings. Add -RemoveData to delete the settings and logs too.
# Usage:  powershell -ExecutionPolicy Bypass -File desinstalar.ps1 [-RemoveData]
# (the Windows installer calls it with -Silent: no questions, no final message)
param([switch]$RemoveData, [switch]$Silent)
$d = $PSScriptRoot
. "$d\_lumivex.ps1"
if (-not $Silent) { Write-Host "== Lumivex uninstall ==" -ForegroundColor Cyan }

& "$d\stop.ps1" | Out-Null
Get-LumivexWindow | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

$links = @(
    (Join-Path ([Environment]::GetFolderPath('Desktop')) "Lumivex.lnk"),
    (Join-Path ([Environment]::GetFolderPath('Programs')) "Lumivex.lnk"),
    (Join-Path ([Environment]::GetFolderPath('Startup')) "Lumivex Motor.lnk"),
    (Join-Path ([Environment]::GetFolderPath('Startup')) "AlienKeys Motor.lnk"),
    (Join-Path ([Environment]::GetFolderPath('Desktop')) "AlienKeys.lnk"))
foreach ($l in $links) { if (Test-Path $l) { Remove-Item $l -Force; "Removed $l" } }

$run = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
foreach ($n in "Lumivex", "AlienKeys") { if (Get-ItemProperty -Path $run -Name $n -ErrorAction SilentlyContinue) { Remove-ItemProperty -Path $run -Name $n; "Removed registry entry $n" } }

$task = "Lumivex Reparar controlador"
if ($env:LUMIVEX_KEEP_TASK) {
    # test hook: skip removing the scheduled task (it needs an administrator prompt)
} elseif (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue) {
    if (-not $Silent) { Write-Host "Removing the controller-repair scheduled task (Windows will ask for administrator permission)..." }
    try {
        Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '-NoProfile', '-Command', "Unregister-ScheduledTask -TaskName '$task' -Confirm:`$false"
    } catch { if (-not $Silent) { Write-Host "Permission not granted: the task was left in place." -ForegroundColor Yellow } }
    if (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue) { if (-not $Silent) { Write-Host "The task is still there (remove it in Task Scheduler if you want)." -ForegroundColor Yellow } } else { "Removed scheduled task" }
}

if ($RemoveData) {
    foreach ($f in "config.json", "config.json.tmp", "engine.log", "engine.log.old", "engine.pid", "engine.stop", "repair.json", "repair_last.txt") { $p = Join-Path $DataDir $f; if (Test-Path $p) { Remove-Item $p -Force; "Removed $f" } }
    foreach ($sub in "capture", "devices") { $p = Join-Path $DataDir $sub; if ($Frozen -and (Test-Path $p)) { Remove-Item $p -Recurse -Force; "Removed $sub" } }
    if ($Frozen -and (Test-Path $DataDir) -and -not (Get-ChildItem $DataDir -Force)) { Remove-Item $DataDir -Force }
}
if (-not $Silent) { Write-Host "Done. You can now delete the folder $d" -ForegroundColor Green }
