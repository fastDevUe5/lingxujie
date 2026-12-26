$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$vcvars = 'C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat'
if (-not (Test-Path $vcvars)) {
    Write-Error "vcvars64.bat not found: $vcvars"
    exit 1
}
Push-Location $here
try {
    $cmd = 'call "' + $vcvars + '" >nul && rc /nologo /fo launcher.res launcher.rc && cl /nologo /utf-8 /EHsc /std:c++17 /O2 /DUNICODE /D_UNICODE LXJLauncher.cpp launcher.res /Fe:LXJLauncher.exe /link /SUBSYSTEM:WINDOWS'
    cmd /c $cmd
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    $exe = Join-Path $here 'LXJLauncher.exe'
    $item = Get-Item $exe
    Write-Output ("BUILD_OK: " + $item.FullName + " (" + $item.Length + " bytes)")
}
finally {
    Pop-Location
}
