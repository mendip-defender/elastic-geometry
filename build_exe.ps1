# Builds dist\ElasticCompression.exe, a single file that runs without Python.
# PyInstaller goes into a local .venv, so the system Python is left alone.
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false
Set-Location $PSScriptRoot

$python = ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { python -m venv .venv }
& $python -m pip install --quiet pyinstaller
if ($LASTEXITCODE) { throw "Could not install PyInstaller" }
& $python -m unittest discover tests
if ($LASTEXITCODE) { throw "Tests failed, so nothing was built" }
& $python -m PyInstaller --noconfirm --onefile --windowed --name ElasticCompression app.py
if ($LASTEXITCODE) { throw "The build failed" }
Write-Host "Built dist\ElasticCompression.exe"
