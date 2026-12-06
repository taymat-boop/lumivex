# Helper (dot-sourced by the other scripts): finds pythonw.exe / python.exe of a real Python 3.10+ install.
function Get-PythonExe([string]$name = "pythonw.exe") {
    $c = @(Get-Command $name -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike "*\WindowsApps\*" } | ForEach-Object { $_.Source })
    foreach ($v in "313", "312", "311", "310") {
        foreach ($root in "$env:LOCALAPPDATA\Programs\Python\Python$v", "$env:ProgramFiles\Python$v") {
            $p = Join-Path $root $name; if (Test-Path $p) { $c += $p }
        }
    }
    foreach ($p in $c) { if ($p -and (Test-Path $p)) { return $p } }
    return $null
}
