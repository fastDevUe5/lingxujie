# Compile C++ changes into the running editor with Live Coding.
#
# The logic moved to Tools/live_compile.sh: the editor's Ctrl+Alt+F11 listener is a RawInput window,
# so synthetic keybd_event never fires it (that was the 180 s timeout). The module's async console
# command `LiveCoding.Compile` is the supported entry; the shell script sends it through MCP and waits
# for "Live coding succeeded" in Saved/Logs/LingXuJie.log.
#
#   powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
#   powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1 -TimeoutSeconds 300
#
# This wrapper is kept so every documented command and AGENTS.md reference keeps working.
# Keep this file ASCII-only.

param(
    [int]$TimeoutSeconds = 180,
    [switch]$NoFocus
)

$ErrorActionPreference = 'Stop'

$bash = 'C:\Program Files\Git\bin\bash.exe'
if (-not (Test-Path $bash)) {
    Write-Host "Git Bash not found: $bash"
    exit 2
}

$script = Join-Path $PSScriptRoot 'live_compile.sh'
& $bash $script --timeout $TimeoutSeconds
exit $LASTEXITCODE
