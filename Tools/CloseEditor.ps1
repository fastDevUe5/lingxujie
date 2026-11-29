#requires -Version 5.1
# Close the editor gracefully so a C++ build can run.
#
# UBT cannot overwrite the loaded game module, so the editor has to exit before BuildAll. This sends
# WM_CLOSE to the editor's main window and waits for the process to go away; it does NOT kill the
# process, so an unsaved-work dialog is still visible to a human if one appears. Save first:
#
#   powershell -ExecutionPolicy Bypass -File Tools\run_python.ps1 -Path Tools\save_all.py
#   powershell -ExecutionPolicy Bypass -File Tools\CloseEditor.ps1 -TimeoutSeconds 90
#
# NOTE: keep this file ASCII-only (PowerShell 5.1 reads BOM-less files as ANSI).

param(
    [int]$TimeoutSeconds = 90
)

$ErrorActionPreference = 'Stop'

Add-Type -Namespace Win32 -Name User32 -MemberDefinition @'
[DllImport("user32.dll", SetLastError = true)]
public static extern bool PostMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);
'@

$editor = Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $editor) {
    Write-Host 'editor: already closed'
    exit 0
}

$handle = $editor.MainWindowHandle
if ($handle -eq [IntPtr]::Zero) {
    Write-Host ('editor: pid ' + $editor.Id + ' has no main window; use Task Manager')
    exit 1
}

$posted = [Win32.User32]::PostMessage($handle, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero)
Write-Host ('editor: sent WM_CLOSE to pid ' + $editor.Id + ' (posted=' + $posted + ')')

$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
while ((Get-Date) -lt $deadline) {
    if (-not (Get-Process -Id $editor.Id -ErrorAction SilentlyContinue)) {
        Write-Host 'editor: closed'
        exit 0
    }
    Start-Sleep -Milliseconds 500
}

Write-Host ('editor: still running after ' + $TimeoutSeconds + 's - a dialog is probably waiting')
Write-Host 'editor: check Tools\Status.ps1 for modal windows, or ask the owner'
exit 1
