# Starts the Lumivex engine in the background (no window). Does nothing if it is already running.
. "$PSScriptRoot\_lumivex.ps1"
$r = Get-LumivexEngine
if ($r) { "Already running (PID $(@($r)[0].ProcessId))"; return }
if (Start-LumivexEngine) { "Engine started" } else { "Python 3.10+ not found. Run instalar.ps1 first." }
