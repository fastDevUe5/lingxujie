#requires -Version 5.1
# Run a Python file inside the running editor through MCP's run_python.
#
#   powershell -ExecutionPolicy Bypass -File Tools\run_python.ps1 -Path Tools\build_fx.py
#   powershell -ExecutionPolicy Bypass -File Tools\run_python.ps1 -Path Saved\scratch\probe.py -Out Saved\probe.txt
#
# This is the preferred way to run editor Python: it executes inside the editor process, so a
# dialog or a lost focus cannot swallow it the way a typed console command can.
#
# Get-Content -Raw hands back a PSObject with provider properties attached and ConvertTo-Json then
# serialises that wrapper instead of the script text (gotcha #119); ReadAllText returns a plain
# string. Keep this file ASCII-only: PowerShell 5.1 reads BOM-less files as ANSI.
param([string]$Path = '', [string]$Out = '')

$ErrorActionPreference = 'Stop'
if (-not $Path) { throw 'usage: run_python.ps1 -Path <python file under the repo root>' }

$root = Split-Path -Parent $PSScriptRoot
$code = [System.IO.File]::ReadAllText((Join-Path $root $Path))
$argsJson = @{ code = $code } | ConvertTo-Json -Depth 4 -Compress
$argsPath = Join-Path $root 'Saved\mcp_args.json'
Set-Content -Path $argsPath -Value $argsJson -Encoding ASCII

$mcpArgs = @('-ExecutionPolicy', 'Bypass', '-File', (Join-Path $root 'Tools\mcp.ps1'),
             '-Toolset', 'lingxujie_tools.level_ops.LingXuJieTools', '-Tool', 'run_python',
             '-ArgsFile', 'Saved\mcp_args.json')
if ($Out) { $mcpArgs += @('-OutFile', $Out) }
& powershell @mcpArgs
