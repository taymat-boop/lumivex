# Stops the Lumivex engine cleanly (asks it to exit; forces it only if it does not answer in 3 seconds).
. "$PSScriptRoot\_lumivex.ps1"
if (-not (Get-LumivexEngine)) { "Not running"; return }
$stop = Join-Path $DataDir "engine.stop"
New-Item -ItemType File -Path $stop -Force | Out-Null
for ($i = 0; $i -lt 30; $i++) { Start-Sleep -Milliseconds 100; if (-not (Get-LumivexEngine)) { "Stopped"; return } }
Get-LumivexEngine | ForEach-Object { Stop-Process -Id $_.ProcessId -Force; "Forced stop PID $($_.ProcessId)" }
Remove-Item $stop -ErrorAction SilentlyContinue
