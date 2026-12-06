# Builds the Windows release:  dist\Lumivex\ (program folder), dist\Lumivex-<version>-portable.zip and, if Inno Setup is installed,
# dist\Lumivex-Setup-<version>.exe.   Usage:  powershell -ExecutionPolicy Bypass -File build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
. "$PSScriptRoot\_python.ps1"
$py = Get-PythonExe "python.exe"
if (-not $py) { throw "Python 3.10+ not found." }
$ver = (& $py -c "import brand; print(brand.APP_VERSION)").Trim()

& $py -m pip install --quiet --disable-pip-version-check -r requirements.txt pyinstaller
Write-Host "== tests ==" -ForegroundColor Cyan
& $py -m unittest discover -s tests
if ($LASTEXITCODE -ne 0) { throw "Tests failed." }

Write-Host "== PyInstaller ==" -ForegroundColor Cyan
if (Test-Path dist\Lumivex) { Remove-Item dist\Lumivex -Recurse -Force }
& $py -m PyInstaller packaging\lumivex.spec --noconfirm --distpath dist --workpath build --log-level WARN
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

$zip = "dist\Lumivex-$ver-portable.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path dist\Lumivex -DestinationPath $zip
Write-Host "Created $zip"

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    Write-Host "== Inno Setup ==" -ForegroundColor Cyan
    & $iscc "/DMyAppVersion=$ver" packaging\lumivex.iss
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed." }
} else {
    Write-Host "Inno Setup not found: installer skipped (install it from https://jrsoftware.org/isinfo.php or let the GitHub workflow build it)." -ForegroundColor Yellow
}
Get-FileHash dist\*.exe, dist\*.zip -Algorithm SHA256 -ErrorAction SilentlyContinue | ForEach-Object { "{0}  {1}" -f $_.Hash, (Split-Path $_.Path -Leaf) }
