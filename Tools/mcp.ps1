#requires -Version 5.1
# Thin forwarder: the MCP client lives in mcp.py, where the JSON is serialised by json, not by hand.
#
#   powershell -ExecutionPolicy Bypass -File Tools\mcp.ps1 -Top "list_toolsets"
#   powershell -ExecutionPolicy Bypass -File Tools\mcp.ps1 -Toolset "..." -Tool "..." `
#       -ArgsFile Saved\mcp_args.json -OutFile Saved\out.txt
#
# NOTE: keep this file ASCII-only (PowerShell 5.1 reads BOM-less files as ANSI).
param(
    [string]$Toolset = '',
    [string]$Tool = '',
    [string]$Top = '',
    [string]$ArgsFile = '',
    [string]$OutFile = ''
)

$ErrorActionPreference = 'Stop'

$python = 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\ThirdParty\Python3\Win64\python.exe'
if (-not (Test-Path $python)) { throw "engine python not found at $python" }

$arguments = @((Join-Path $PSScriptRoot 'mcp.py'))
if ($Toolset) { $arguments += @('--toolset', $Toolset) }
if ($Tool) { $arguments += @('--tool', $Tool) }
if ($Top) { $arguments += @('--top', $Top) }
if ($ArgsFile) { $arguments += @('--args-file', $ArgsFile) }
if ($OutFile) { $arguments += @('--out-file', $OutFile) }

& $python @arguments
exit $LASTEXITCODE
