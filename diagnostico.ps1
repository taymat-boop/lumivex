# Asistente para equipos nuevos: escanea los dispositivos, captura lo que la app del fabricante envia y genera un informe.
# Se vuelve a abrir solo como administrador (la captura USB lo exige).
$d = $PSScriptRoot
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
    Start-Process powershell -Verb RunAs -ArgumentList '-NoExit', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`""
    return
}
. "$d\_lumivex.ps1"
if ($Frozen) {
    Set-Location $DataDir
    & (Join-Path $d "LumivexTools.exe") capture
} else {
    $py = Get-PythonExe "python.exe"
    if (-not $py) { "No se encontro Python."; return }
    Set-Location $d
    & $py capture.py
}
"`nListo. El informe esta en: $DataDir\capture  (envia informe.txt e informe.json)"
