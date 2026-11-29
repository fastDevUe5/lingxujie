#requires -Version 5.1
# Thin forwarder: the work lives in build_level.sh. The editor must be closed.
#
#   powershell -ExecutionPolicy Bypass -File Tools\BuildLevel.ps1
#
# NOTE: keep this file ASCII-only (PowerShell 5.1 reads BOM-less files as ANSI).

$ErrorActionPreference = 'Stop'

$bash = 'C:\Program Files\Git\bin\bash.exe'
if (-not (Test-Path $bash)) { throw "bash not found at $bash (install Git for Windows)" }

& $bash (Join-Path $PSScriptRoot 'build_level.sh')
exit $LASTEXITCODE
