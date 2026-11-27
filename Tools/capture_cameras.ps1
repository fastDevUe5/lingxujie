#requires -Version 5.1
# Capture the fixed P1 comparison cameras through MCP and save one PNG per camera.
#
#   powershell -ExecutionPolicy Bypass -File Tools\capture_cameras.ps1
#
# The camera list lives in Assets/Map/cameras.json so two runs (before and after a change) use
# identical transforms. The MCP helper writes the tool result as text, so the base64 image is
# pulled out of that text here (the same job Tools/mcp_capture.py does, without needing Python).
#
# NOTE: keep this file ASCII-only (PowerShell 5.1 reads BOM-less files as ANSI).

param(
    [string]$Cameras = 'Assets\Map\cameras.json',
    [string]$OutDir = 'Saved\Screenshots'
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$OutPath = Join-Path $Root $OutDir
New-Item -ItemType Directory -Force -Path $OutPath | Out-Null

$data = Get-Content (Join-Path $Root $Cameras) -Raw | ConvertFrom-Json
$argsFile = Join-Path $Root 'Saved\mcp_args.json'
$rawRel = 'Saved\mcp_cam_raw.txt'
$ok = 0
$fail = 0

foreach ($cam in $data.cameras) {
    $payload = @{
        captureTransform = @{
            location = @{ x = [double]$cam.x; y = [double]$cam.y; z = [double]$cam.z }
            rotation = @{ pitch = [double]$cam.pitch; yaw = [double]$cam.yaw; roll = 0 }
        }
        # Gotcha 118: the wrapper has no defaults, and the real fields are these six; setting
        # maxLabelDistance to 0 is what actually hides the actor labels.
        annotations = @{
            gridSpacing = 0; gridExtent = 0; gridHeight = 0
            maxLabelDistance = 0; classFilter = $null; maxLabels = 0
        }
    } | ConvertTo-Json -Depth 6
    Set-Content -Path $argsFile -Value $payload -Encoding ASCII

    & powershell -ExecutionPolicy Bypass -File (Join-Path $Root 'Tools\mcp.ps1') `
        -Toolset 'EditorToolset.EditorAppToolset' -Tool 'CaptureViewport' `
        -ArgsFile $argsFile -OutFile $rawRel | Out-Null

    $raw = Get-Content (Join-Path $Root $rawRel) -Raw
    $png = Join-Path $OutPath ('cam_' + $cam.name + '.png')
    $start = $raw.IndexOf('"data"')
    if ($start -lt 0) {
        $fail++
        Write-Host ('FAIL ' + $cam.name + ': no image data')
        continue
    }
    $colon = $raw.IndexOf(':', $start)
    $q1 = $raw.IndexOf('"', $colon + 1)
    $q2 = $raw.IndexOf('"', $q1 + 1)
    $b64 = $raw.Substring($q1 + 1, $q2 - $q1 - 1)
    [System.IO.File]::WriteAllBytes($png, [System.Convert]::FromBase64String($b64))
    $ok++
    Write-Host ('OK   ' + $cam.name + ' -> ' + $png)
}

Write-Host ('cameras: ' + $ok + ' ok, ' + $fail + ' failed')
if ($fail -gt 0) { exit 1 }
