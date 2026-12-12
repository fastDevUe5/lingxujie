#requires -Version 5.1
<#
.SYNOPSIS
Read the Live Coding console: dump its text and save a PNG of the window.

.DESCRIPTION
When a Live Coding patch fails, the editor log only says
  "Live coding failed, please see Live console for more information"
and the real compiler output exists only in the LiveCodingConsole console window, which the
engine spawns hidden. Tools/live_compile.sh therefore reports failure without the reason.

This script:
  1. attaches to that process's console from a short-lived child PowerShell and reads the
     screen buffer as text, so "error C2039 ..." can be grepped and pasted;
  2. captures the same window with PrintWindow to a PNG, as evidence for the block record.

Promoted on 2026-12-12 from Kimi's Saved/scratch/unhide_lc_console.ps1 and
Saved/scratch/dump_lc_console.ps1 (2026-12-01), because Saved/ is subject to the cleanup
rule. The window part keeps the proven behaviour (no SetForegroundWindow, so focus is never
stolen); the text part replaces the ConDump.dll dependency with inline interop.

References: Docs/UE5-Gotchas.md #159, Docs/UE5-Knowledge/live-coding-and-toolchain.md.

.PARAMETER ProcessName
Process that owns the console. Default LiveCodingConsole. Any process works, which is how the
mechanism can be tested without a failing compile.

.PARAMETER TargetPid
Explicit pid; overrides ProcessName.

.PARAMETER OutFile
PNG path. Default: Saved/Screenshots/live_coding_console_<timestamp>.png

.PARAMETER NoScreenshot
Text only (skips PrintWindow).

.EXAMPLE
powershell -ExecutionPolicy Bypass -File Tools\live_coding_console.ps1
# PROCESS pid=1234 name=LiveCodingConsole
# TEXT_LINES 12
# error C2039: 'GetImportedModel': is not a member of 'USkeletalMesh'
# SAVED C:\...\Saved\Screenshots\live_coding_console_20261212_181500.png

.EXAMPLE
powershell -ExecutionPolicy Bypass -File Tools\live_coding_console.ps1 -ProcessName conhost -NoScreenshot
# mechanism test: prints TEXT_LINES and the console text of that conhost
#>
[CmdletBinding()]
param(
    [string]$ProcessName = 'LiveCodingConsole',
    [int]$TargetPid = 0,
    [string]$OutFile = '',
    [switch]$NoScreenshot
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

$proc = $null
if ($TargetPid -ne 0) {
    $proc = Get-Process -Id $TargetPid -ErrorAction SilentlyContinue
} else {
    $proc = Get-Process -Name $ProcessName -ErrorAction SilentlyContinue | Select-Object -First 1
}
if (-not $proc) {
    Write-Host ('NO_PROCESS ' + $ProcessName)
    Write-Host '  Live Coding spawns its console only while compiling; on failure it stays open.'
    Write-Host '  run: bash Tools/live_compile.sh  (wait for Live coding failed), then retry.'
    exit 1
}
Write-Host ('PROCESS pid=' + $proc.Id + ' name=' + $proc.ProcessName)

# ---- 1. text dump ---------------------------------------------------------
# A console app cannot AttachConsole to another console while it has one, so the read runs in
# a child PowerShell that detaches first. The child writes the text to a file; the parent
# prints it, because the child's own stdout is gone after FreeConsole.
$helper = Join-Path $env:TEMP ('lc_console_dump_' + $proc.Id + '.ps1')
$textFile = Join-Path $env:TEMP ('lc_console_dump_' + $proc.Id + '.txt')
$source = @'
param([int]$PidToAttach, [string]$OutFile)
$interop = @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public struct COORD { public short X; public short Y; }
public struct SMALL_RECT { public short Left; public short Top; public short Right; public short Bottom; }
public struct CONSOLE_SCREEN_BUFFER_INFO {
    public COORD dwSize; public COORD dwCursorPosition; public short wAttributes;
    public SMALL_RECT srWindow; public COORD dwMaximumWindowSize;
}
public static class ConDump {
    [DllImport("kernel32.dll", SetLastError = true)] public static extern bool AttachConsole(uint dwProcessId);
    [DllImport("kernel32.dll", SetLastError = true)] public static extern bool FreeConsole();
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] public static extern IntPtr CreateFile(string name, uint access, uint share, IntPtr security, uint disposition, uint flags, IntPtr template);
    [DllImport("kernel32.dll")] public static extern bool GetConsoleScreenBufferInfo(IntPtr h, out CONSOLE_SCREEN_BUFFER_INFO info);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] public static extern bool ReadConsoleOutputCharacter(IntPtr h, StringBuilder s, uint n, COORD c, out uint read);
    public static IntPtr OpenConsoleOut() {
        const uint GENERIC_READ_WRITE = 0xC0000000;
        const uint SHARE_READ_WRITE = 3;
        const uint OPEN_EXISTING = 3;
        return CreateFile("CONOUT$", GENERIC_READ_WRITE, SHARE_READ_WRITE, IntPtr.Zero, OPEN_EXISTING, 0, IntPtr.Zero);
    }
}
"@
Add-Type -TypeDefinition $interop
[void][ConDump]::FreeConsole()
if (-not [ConDump]::AttachConsole([uint32]$PidToAttach)) {
    'ATTACH_FAILED' | Set-Content -Path $OutFile -Encoding UTF8
    exit 2
}
try {
    # CONOUT$ must be opened after AttachConsole: the child's own std handles point at the
    # parent's pipe and are not replaced by the attach, so GetStdHandle would give a bad handle.
    $handle = [ConDump]::OpenConsoleOut()
    if ($handle -eq [IntPtr]::Zero -or $handle -eq [IntPtr](-1)) {
        'CONOUT_OPEN_FAILED' | Set-Content -Path $OutFile -Encoding UTF8
        exit 4
    }
    $info = New-Object CONSOLE_SCREEN_BUFFER_INFO
    if (-not [ConDump]::GetConsoleScreenBufferInfo($handle, [ref]$info)) {
        'INFO_FAILED' | Set-Content -Path $OutFile -Encoding UTF8
        exit 3
    }
    # Read only the visible window width: the buffer can be wider than the window and the
    # cells past the right edge hold stale characters that show up as stray glyphs.
    $width = [Math]::Min([int]$info.dwSize.X, [int]$info.srWindow.Right - [int]$info.srWindow.Left + 1)
    $lines = New-Object System.Collections.Generic.List[string]
    for ($y = $info.srWindow.Top; $y -le $info.srWindow.Bottom; $y++) {
        $sb = New-Object System.Text.StringBuilder ($width + 1)
        $read = 0
        $coord = New-Object COORD
        $coord.X = 0
        $coord.Y = $y
        [void][ConDump]::ReadConsoleOutputCharacter($handle, $sb, [uint32]$width, $coord, [ref]$read)
        # conhost leaks private-use glyph codes (U+E000..U+F8FF) past the real text; cut there.
        $raw = ($sb.ToString() -split '[\uE000-\uF8FF]')[0]
        $line = ($raw -replace '[\x00-\x1F\x7F]', ' ').TrimEnd()
        if ($line.Trim().Length -gt 0) { $lines.Add($line) }
    }
    $lines | Set-Content -Path $OutFile -Encoding UTF8
} finally {
    [void][ConDump]::FreeConsole()
}
exit 0
'@
Set-Content -Path $helper -Value $source -Encoding ASCII
Remove-Item -LiteralPath $textFile -Force -ErrorAction SilentlyContinue
& powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $helper -PidToAttach $proc.Id -OutFile $textFile | Out-Null
$text = @()
if (Test-Path -LiteralPath $textFile) {
    $text = @(Get-Content -LiteralPath $textFile -Encoding UTF8 |
        ForEach-Object { ($_ -replace '[\x00-\x1F\x7F]', ' ').TrimEnd() } |
        Where-Object { $_.Trim().Length -gt 0 })
}
Remove-Item -LiteralPath $helper -Force -ErrorAction SilentlyContinue

if ($text.Count -eq 0) {
    Write-Host 'TEXT_NONE (console buffer empty or not attachable)'
} elseif ($text.Count -eq 1 -and $text[0] -in @('ATTACH_FAILED', 'INFO_FAILED', 'CONOUT_OPEN_FAILED')) {
    Write-Host ('TEXT_' + $text[0])
} else {
    $total = $text.Count
    $shown = @($text | Select-Object -Last 40)
    Write-Host ('TEXT_LINES ' + $total + ' (showing last ' + $shown.Count + ')')
    foreach ($line in $shown) { Write-Host $line }
}

# ---- 2. window screenshot -------------------------------------------------
if ($NoScreenshot) {
    exit 0
}

if (-not ('LcjWin32' -as [type])) {
    Add-Type -Namespace LcjWin32 -Name Find -MemberDefinition @'
public delegate bool EnumWindowsProc(System.IntPtr hWnd, System.IntPtr lParam);
[DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, System.IntPtr l);
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(System.IntPtr hWnd, out uint pid);
[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(System.IntPtr hWnd, System.Text.StringBuilder s, int n);
[DllImport("user32.dll")] public static extern bool ShowWindow(System.IntPtr hWnd, int cmd);
[DllImport("user32.dll")] public static extern bool GetWindowRect(System.IntPtr hWnd, out RECT r);
[DllImport("user32.dll")] public static extern bool PrintWindow(System.IntPtr hWnd, System.IntPtr hdc, uint flags);
public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
'@
}

$script:candidates = New-Object System.Collections.Generic.List[object]
$pids = @($proc.Id)
$callback = {
    param($h, $l)
    $owner = 0
    [void][LcjWin32.Find]::GetWindowThreadProcessId($h, [ref]$owner)
    if ($pids -contains $owner) {
        $sb = New-Object System.Text.StringBuilder 256
        [void][LcjWin32.Find]::GetClassName($h, $sb, 256)
        $r = New-Object LcjWin32.Find+RECT
        [void][LcjWin32.Find]::GetWindowRect($h, [ref]$r)
        $w = $r.Right - $r.Left
        $hgt = $r.Bottom - $r.Top
        $script:candidates.Add([pscustomobject]@{ Handle = $h; Class = $sb.ToString(); Width = $w; Height = $hgt })
    }
    return $true
}
[void][LcjWin32.Find]::EnumWindows($callback, [IntPtr]::Zero)

if ($script:candidates.Count -eq 0) {
    Write-Host 'NO_WINDOW (process has no top-level window in this session)'
    exit 1
}
Write-Host ('WINDOWS ' + $script:candidates.Count)
$verboseWindows = ($VerbosePreference -ne 'SilentlyContinue')
foreach ($c in ($script:candidates | Select-Object -First $(if ($verboseWindows) { 9999 } else { 6 }))) {
    Write-Host ('CANDIDATE hwnd=' + $c.Handle + ' class=' + $c.Class + ' size=' + $c.Width + 'x' + $c.Height)
}

# Pick the console window, not whatever window the process happens to own first: an editor
# process also owns 1x1 helper windows (CoreWindow / IME) that PrintWindow turns into a blank
# 120-byte PNG.
$consoleClasses = @('ConsoleWindowClass', 'PseudoConsoleWindow', 'CASCADIA_HOSTING_WINDOW_CLASS')
$chosen = $script:candidates | Where-Object { $consoleClasses -contains $_.Class } | Select-Object -First 1
$why = 'console class'
if (-not $chosen) {
    $chosen = $script:candidates | Where-Object { $_.Width -gt 200 -and $_.Height -gt 100 } | Select-Object -First 1
    $why = 'largest ordinary window'
}
if (-not $chosen) {
    $chosen = $script:candidates | Sort-Object { $_.Width * $_.Height } -Descending | Select-Object -First 1
    $why = 'fallback'
}
Write-Host ('CHOSEN hwnd=' + $chosen.Handle + ' class=' + $chosen.Class + ' (' + $why + ')')

$target = $chosen.Handle
# SW_SHOWNA = 8: show without activating, so the console appears without stealing focus.
[void][LcjWin32.Find]::ShowWindow($target, 8)
Start-Sleep -Milliseconds 300
$rect = New-Object LcjWin32.Find+RECT
[void][LcjWin32.Find]::GetWindowRect($target, [ref]$rect)
$width = $rect.Right - $rect.Left
$height = $rect.Bottom - $rect.Top
Write-Host ('RECT ' + $width + 'x' + $height)
if ($width -le 1 -or $height -le 1) { Write-Host 'RECT_EMPTY'; exit 1 }

if (-not $OutFile) {
    $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
    $OutFile = Join-Path $root ('Saved\Screenshots\live_coding_console_' + $stamp + '.png')
}
$OutFile = [System.IO.Path]::GetFullPath($OutFile)
$folder = Split-Path -Parent $OutFile
if (-not (Test-Path -LiteralPath $folder)) { New-Item -ItemType Directory -Path $folder -Force | Out-Null }

Add-Type -AssemblyName System.Drawing
$bitmap = New-Object System.Drawing.Bitmap $width, $height
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$hdc = $graphics.GetHdc()
# 2 = PW_RENDERFULLCONTENT, needed for consoles drawn by the compositor.
[void][LcjWin32.Find]::PrintWindow($target, $hdc, 2)
$graphics.ReleaseHdc($hdc)
$graphics.Dispose()
$bitmap.Save($OutFile, [System.Drawing.Imaging.ImageFormat]::Png)
$bitmap.Dispose()
Write-Host ('SAVED ' + $OutFile)
exit 0
