<#
.SYNOPSIS
    Build MousePulse standalone Windows executable, portable ZIP, and optional Inno Setup installer.
#>
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir

$PythonExe = Join-Path $RootDir ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    throw "Virtual environment python not found at $PythonExe"
}

Write-Host "1/4 Generating MousePulse Windows icon..."
& $PythonExe "packaging\generate_icon.py" "packaging\mousepulse.ico"
if ($LASTEXITCODE -ne 0) { throw "Icon generation failed." }

Write-Host "2/4 Building PyInstaller --onedir bundle..."
& $PythonExe -m PyInstaller --clean --noconfirm "packaging\mousepulse.spec"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

Write-Host "3/4 Creating portable ZIP archive..."
$ZipPath = Join-Path $RootDir "dist\MousePulse-win64-portable.zip"
if (Test-Path $ZipPath) { Remove-Item $ZipPath -Force }
& $PythonExe -c "import shutil; shutil.make_archive(r'dist\MousePulse-win64-portable', 'zip', r'dist', 'MousePulse')"
if ($LASTEXITCODE -ne 0) { throw "Portable ZIP creation failed." }

$IsccCandidates = @(
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe"
)
$IsccExe = $IsccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $IsccExe) {
    $Cmd = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
    if ($Cmd) { $IsccExe = $Cmd.Source }
}

if ($IsccExe) {
    Write-Host "4/4 Compiling Inno Setup installer with $IsccExe..."
    & $IsccExe "packaging\installer.iss"
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed." }
} else {
    Write-Host "4/4 Inno Setup (ISCC.exe) not installed; skipped installer EXE compilation."
    Write-Host "    Portable bundle ready at: dist\MousePulse\MousePulse.exe and $ZipPath"
    Write-Host "    To build Setup EXE later, install Inno Setup 6 and run: ISCC.exe packaging\installer.iss"
}
