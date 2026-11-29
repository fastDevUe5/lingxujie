#requires -Version 5.1
# Builds the LingXuJie C++ module and regenerates the sandbox level.
#
#   -SkipLevel   compile only. Regenerating the level clears every actor first, so anything that
#                lives only in the .umap is gone (NEXT-SESSION 283). A C++ change needs the compile,
#                not the level: use this switch for C++ work.
#   -SkipBuild   regenerate the level only, when the code did not change.
#
# NOTE: keep this file ASCII-only (PowerShell 5.1 reads BOM-less files as ANSI).
param(
    [switch]$SkipLevel,
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$UE = 'C:\Program Files\Epic Games\UE_5.8'
$Project = Join-Path $Root 'LingXuJie.uproject'
$LogDir = Join-Path $Root 'Saved\Logs'
$Cmd = Join-Path $UE 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

if ($SkipBuild) {
    Write-Host "== 1/2  skipped (-SkipBuild) =="
} else {
    Write-Host "== 1/2  Building LingXuJieEditor =="
    # A running editor holds the Live Coding mutex and makes UBT fail in a confusing way.
    # Say so up front instead of letting the user decode "Unable to build while Live Coding is active".
    $editor = Get-Process UnrealEditor -ErrorAction SilentlyContinue
    if ($editor) {
        Write-Host ("WARNING: UnrealEditor is running (pid {0}). Close it if the build fails with a Live Coding mutex error." -f (($editor | ForEach-Object { $_.Id }) -join ',')) -ForegroundColor Yellow
    }
    $buildLog = Join-Path $LogDir 'build.log'
    $buildScript = Join-Path $UE 'Engine\Build\BatchFiles\Build.bat'
    & $buildScript LingXuJieEditor Win64 Development "-Project=$Project" -WaitMutex -NoHotReloadFromIDE *>&1 | Out-File -FilePath $buildLog -Encoding utf8
    $buildExit = $LASTEXITCODE
    Select-String -Path $buildLog -Pattern 'error|Result:|Output binary' | Select-Object -Last 20 | ForEach-Object { $_.Line }
    Write-Host "build exit code: $buildExit"
    if ($buildExit -ne 0) {
        Write-Host "BUILD FAILED - see $buildLog"
        if ($editor) {
            Write-Host "HINT: UnrealEditor is open - its Live Coding mutex blocks UBT. Close the editor and rerun." -ForegroundColor Yellow
        }
        exit $buildExit
    }
}

if ($SkipLevel) {
    Write-Host "== 2/2  skipped (-SkipLevel): the level is untouched =="
    Write-Host "== Done =="
    exit 0
}

Write-Host "== 2/2  Generating /Game/Maps/LingXuJie with Python =="
$levelLog = Join-Path $LogDir 'levelgen.log'
& $Cmd "$Project" -run=pythonscript -script="$(Join-Path $Root 'Tools\build_level.py')" -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput *>&1 | Out-File -FilePath $levelLog -Encoding utf8
$levelExit = $LASTEXITCODE
Select-String -Path $levelLog -Pattern 'LogPython: \[LingXuJie\]|Exception|Error:' | Select-Object -Last 25 | ForEach-Object { $_.Line }
Write-Host "levelgen exit code: $levelExit"
if ($levelExit -ne 0) { exit $levelExit }

Write-Host "== Done =="
