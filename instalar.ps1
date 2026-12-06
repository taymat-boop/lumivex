# Lumivex installer (per user, no administrator rights needed).
#   - checks that Python 3.10+ is installed
#   - installs the only dependency (numpy, used for the audio analysis)
#   - creates the Desktop and Start Menu shortcuts
#   - starts the engine
# Usage:  right-click > Run with PowerShell   (or)   powershell -ExecutionPolicy Bypass -File instalar.ps1 [-Autostart]
param([switch]$Autostart, [switch]$NoStart)
$ErrorActionPreference = "Stop"
$d = $PSScriptRoot
. "$d\_python.ps1"

Write-Host "== Lumivex setup ==" -ForegroundColor Cyan
$py = Get-PythonExe "python.exe"
if (-not $py) {
    Write-Host "Python 3.10 or newer was not found." -ForegroundColor Yellow
    Write-Host "Install it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH') or run:"
    Write-Host "    winget install Python.Python.3.12"
    Write-Host "Then run this script again."
    return
}
$ver = & $py -c "import sys; print('%d.%d' % sys.version_info[:2])"
if ([version]$ver -lt [version]"3.10") { Write-Host "Python $ver is too old: Lumivex needs 3.10 or newer." -ForegroundColor Yellow; return }
if (-not (Test-Path (Join-Path (Split-Path $py) "pythonw.exe"))) { Write-Host "pythonw.exe not found next to $py" -ForegroundColor Yellow; return }
Write-Host "Python $ver found: $py"

Write-Host "Installing dependencies (numpy)..."
& $py -m pip install --quiet --disable-pip-version-check -r "$d\requirements.txt"
if ($LASTEXITCODE -ne 0) { Write-Host "pip could not install numpy. Lumivex will still work, but without music reaction." -ForegroundColor Yellow }

# shortcuts
& "$d\crear_accesos.ps1"
$pyw = Get-PythonExe "pythonw.exe"
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) "Lumivex.lnk"
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($menu)
$s.TargetPath = $pyw; $s.Arguments = "`"$d\gui.py`""; $s.WorkingDirectory = $d; $s.IconLocation = "$d\assets\lumivex.ico"; $s.Description = "Lumivex - keyboard lighting control"; $s.Save()
Write-Host "Created $menu"

if ($Autostart) {
    $startup = Join-Path ([Environment]::GetFolderPath('Startup')) "Lumivex Motor.lnk"
    $a = (New-Object -ComObject WScript.Shell).CreateShortcut($startup)
    $a.TargetPath = "powershell.exe"; $a.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$d\autostart.ps1`""; $a.IconLocation = "$d\assets\lumivex.ico"; $a.Save()
    Write-Host "The engine will start with Windows."
}
if (-not $NoStart) { & "$d\start.ps1"; Start-Process $pyw -ArgumentList "`"$d\gui.py`"" -WorkingDirectory $d }
Write-Host "Done. Open Lumivex from the Desktop or the Start Menu." -ForegroundColor Green
