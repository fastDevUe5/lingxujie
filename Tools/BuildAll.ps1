#requires -Version 5.1
# Thin forwarder: the build logic lives in build_all.sh, where quoting is not a trap.
#
#   powershell -ExecutionPolicy Bypass -File Tools\BuildAll.ps1
#   powershell -ExecutionPolicy Bypass -File Tools\BuildAll.ps1 -SkipLevel
#
# NOTE: keep this file ASCII-only (PowerShell 5.1 reads BOM-less files as ANSI).
param(
    [switch]$SkipLevel,
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'

$bash = 'C:\Program Files\Git\bin\bash.exe'
if (-not (Test-Path $bash)) { throw "bash not found at $bash (install Git for Windows)" }

$arguments = @()
if ($SkipLevel) { $arguments += '--skip-level' }
if ($SkipBuild) { $arguments += '--skip-build' }

& $bash (Join-Path $PSScriptRoot 'build_all.sh') @arguments
exit $LASTEXITCODE
