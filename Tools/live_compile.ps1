# Compile C++ changes into the running editor with Live Coding - the official iteration path.
#
# Why this exists: the project's habit was to kill the editor, run UBT, and start the editor again for every
# C++ tweak. That loses the world state, the camera, PIE, and every asset operation in flight. Live Coding is
# the engine's own answer: it patches the module in place and the editor keeps running.
#
# Trigger: Ctrl+Alt+F11 in the editor (the Live Coding button in the status bar does the same).
# Verified by: the log line "Live coding succeeded" (or "failed"), plus the module timestamp.
#
#   powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
#   powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1 -TimeoutSeconds 300
#
# When Live Coding is NOT the right tool (fall back to closing the editor and running UBT):
#   * the change adds or removes UPROPERTY / UFUNCTION / UCLASS members, or edits a UCLASS layout, which
#     Live Coding reports as needing a full restart;
#   * the log says "Live coding failed" and the reason is not a code error;
#   * you are building a package or running a commandlet.
#
# Keep this file ASCII-only.

param(
    [int]$TimeoutSeconds = 180,
    [switch]$NoFocus
)

$ErrorActionPreference = 'Stop'

Add-Type -Namespace Win32 -Name LiveCodingKeys -MemberDefinition @'
[DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, System.UIntPtr dwExtraInfo);
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(System.IntPtr hWnd);
'@

$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root 'Saved\Logs\LingXuJie.log'
$module = Join-Path $root 'Binaries\Win64\UnrealEditor-LingXuJie.dll'

$editor = Get-Process UnrealEditor -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $editor) {
    Write-Host 'editor is not running: start it with Tools\EditorGuard.ps1 -Action restart (or run UBT for a fresh build)'
    exit 2
}
if (-not (Test-Path $log)) {
    Write-Host ("log not found: {0}" -f $log)
    exit 2
}

$startLength = (Get-Item $log).Length
$moduleBefore = if (Test-Path $module) { (Get-Item $module).LastWriteTime } else { $null }

if (-not $NoFocus) {
    [void][Win32.LiveCodingKeys]::SetForegroundWindow($editor.MainWindowHandle)
    Start-Sleep -Milliseconds 400
}

# Live Coding cannot patch while PIE is running; stop PIE first instead of letting the compile fail with
# "The Editor is currently in a play mode" (repeatedly hit on 2026-11-30).
$mcp = Join-Path $PSScriptRoot 'mcp.ps1'
$empty = Join-Path $root 'Saved\mcp_empty.json'
if (-not (Test-Path $empty)) { Set-Content -Path $empty -Value '{}' -Encoding ASCII }
if (Test-Path $mcp) {
    & powershell -ExecutionPolicy Bypass -File $mcp -Toolset 'EditorToolset.EditorAppToolset' -Tool 'StopPIE' -ArgsFile $empty -OutFile (Join-Path $root 'Saved\mcp_pie.txt') | Out-Null
    Start-Sleep -Milliseconds 600
}

Write-Host ("triggering Live Coding (Ctrl+Alt+F11) in pid {0}" -f $editor.Id)
# VK_CONTROL 0x11, VK_MENU (Alt) 0x12, VK_F11 0x7A. KEYEVENTF_KEYUP = 2.
[Win32.LiveCodingKeys]::keybd_event(0x11, 0, 0, [System.UIntPtr]::Zero)
[Win32.LiveCodingKeys]::keybd_event(0x12, 0, 0, [System.UIntPtr]::Zero)
[Win32.LiveCodingKeys]::keybd_event(0x7A, 0, 0, [System.UIntPtr]::Zero)
Start-Sleep -Milliseconds 120
[Win32.LiveCodingKeys]::keybd_event(0x7A, 0, 2, [System.UIntPtr]::Zero)
[Win32.LiveCodingKeys]::keybd_event(0x12, 0, 2, [System.UIntPtr]::Zero)
[Win32.LiveCodingKeys]::keybd_event(0x11, 0, 2, [System.UIntPtr]::Zero)

$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$result = $null
$lines = @()
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 800
    if (-not (Get-Process -Id $editor.Id -ErrorAction SilentlyContinue)) {
        Write-Host 'editor process exited during Live Coding'
        exit 3
    }
    $stream = [System.IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
    try {
        [void]$stream.Seek($startLength, 'Begin')
        $reader = New-Object System.IO.StreamReader($stream)
        $text = $reader.ReadToEnd()
        $reader.Dispose()
    } finally {
        $stream.Dispose()
    }
    if ($text -match 'Live coding succeeded') { $result = 'succeeded'; $lines = ($text -split "`n" | Where-Object { $_ -match 'Live coding' }); break }
    if ($text -match 'Live coding failed') { $result = 'failed'; $lines = ($text -split "`n" | Where-Object { $_ -match 'Live coding|error' }); break }
}

if ($null -eq $result) {
    Write-Host ("no Live Coding result within {0}s - check that the editor window accepts Ctrl+Alt+F11 (Edit > Editor Preferences > Live Coding = enabled)" -f $TimeoutSeconds)
    exit 4
}

foreach ($line in $lines) { Write-Host ('  ' + $line.Trim()) }

$moduleAfter = if (Test-Path $module) { (Get-Item $module).LastWriteTime } else { $null }
Write-Host ("result: Live coding {0}" -f $result)
Write-Host ("module: {0} -> {1}" -f $moduleBefore, $moduleAfter)
Write-Host ("editor pid {0} still running, world state preserved" -f $editor.Id)

if ($result -ne 'succeeded') { exit 1 }
exit 0
