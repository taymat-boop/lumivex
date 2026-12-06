# Helper (dot-sourced by the other scripts). Works for both layouts:
#   installed : Lumivex.exe next to the scripts  -> engine = "Lumivex.exe --engine", user data in %LOCALAPPDATA%\Lumivex
#   source    : Python scripts in this folder   -> engine = "pythonw engine.py",     user data in this folder
$AppDir = $PSScriptRoot
$Frozen = Test-Path (Join-Path $AppDir "Lumivex.exe")
$DataDir = if ($Frozen) { Join-Path $env:LOCALAPPDATA "Lumivex" } else { $AppDir }
if (-not (Test-Path $DataDir)) { New-Item -ItemType Directory -Path $DataDir -Force | Out-Null }
if (-not $Frozen) { . (Join-Path $AppDir "_python.ps1") }

function Get-LumivexEngine {
    if ($Frozen) {
        Get-CimInstance Win32_Process -Filter "Name='Lumivex.exe'" | Where-Object { $_.CommandLine -like "*--engine*" }
    } else {
        Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object { $_.CommandLine -like "*$AppDir*engine.py*" }
    }
}
function Get-LumivexWindow {
    if ($Frozen) {
        Get-CimInstance Win32_Process -Filter "Name='Lumivex.exe'" | Where-Object { $_.CommandLine -notlike "*--engine*" }
    } else {
        Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object { $_.CommandLine -like "*$AppDir*gui.py*" }
    }
}
function Start-LumivexEngine {
    if ($Frozen) { Start-Process -FilePath (Join-Path $AppDir "Lumivex.exe") -ArgumentList "--engine" -WorkingDirectory $DataDir -WindowStyle Hidden; return $true }
    $py = Get-PythonExe "pythonw.exe"
    if (-not $py) { return $false }
    Start-Process -FilePath $py -ArgumentList "`"$AppDir\engine.py`"" -WorkingDirectory $AppDir -WindowStyle Hidden
    return $true
}
