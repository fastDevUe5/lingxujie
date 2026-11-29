#requires -Version 5.1
# Thin forwarder: the work lives in capture_cameras.sh.
#
#   powershell -ExecutionPolicy Bypass -File Tools\capture_cameras.ps1
#   powershell -ExecutionPolicy Bypass -File Tools\capture_cameras.ps1 -Cameras Assets\Map\cameras.json -OutDir Saved\Screenshots
#
# NOTE: keep this file ASCII-only (PowerShell 5.1 reads BOM-less files as ANSI).
param(
    [string]$Cameras = '',
    [string]$OutDir = ''
)

$ErrorActionPreference = 'Stop'

$bash = 'C:\Program Files\Git\bin\bash.exe'
if (-not (Test-Path $bash)) { throw "bash not found at $bash (install Git for Windows)" }

$arguments = @()
if ($Cameras) { $arguments += $Cameras }
if ($OutDir) { $arguments += $OutDir }

& $bash (Join-Path $PSScriptRoot 'capture_cameras.sh') @arguments
exit $LASTEXITCODE
