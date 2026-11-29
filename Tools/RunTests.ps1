#requires -Version 5.1
# Thin forwarder: the work lives in run_tests.sh.
#
#   powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1
#
# Exit code: 0 = all passed, 1 = failures or no tests ran.
# NOTE: keep this file ASCII-only (PowerShell 5.1 reads BOM-less files as ANSI).

$ErrorActionPreference = 'Stop'

$bash = 'C:\Program Files\Git\bin\bash.exe'
if (-not (Test-Path $bash)) { throw "bash not found at $bash (install Git for Windows)" }

& $bash (Join-Path $PSScriptRoot 'run_tests.sh')
exit $LASTEXITCODE
