# Creates the Lumivex desktop shortcut (and removes the shortcuts of the old AlienKeys name, if any).
$d = $PSScriptRoot
. "$d\_python.ps1"
$py = Get-PythonExe "pythonw.exe"
if (-not $py) { "Python 3.10+ not found. Run instalar.ps1 first."; return }
$desk = [Environment]::GetFolderPath('Desktop')
foreach ($old in @("$desk\AlienKeys.lnk", "$desk\AlienKeys Motor.lnk")) { if (Test-Path $old) { Remove-Item $old -Force; "Removed $old" } }
$w = New-Object -ComObject WScript.Shell
$s = $w.CreateShortcut("$desk\Lumivex.lnk")
$s.TargetPath = $py
$s.Arguments = "`"$d\gui.py`""
$s.WorkingDirectory = $d
$s.IconLocation = "$d\assets\lumivex.ico"
$s.Description = "Lumivex - keyboard lighting control"
$s.Save()
"Created $desk\Lumivex.lnk"
