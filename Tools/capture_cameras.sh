#!/usr/bin/env bash
# Capture the fixed P1 comparison cameras through MCP, one PNG per camera.
#
#   "C:\Program Files\Git\bin\bash.exe" Tools/capture_cameras.sh
#   "C:\Program Files\Git\bin\bash.exe" Tools/capture_cameras.sh Assets/Map/cameras.json Saved/Screenshots
#
# The camera list lives in Assets/Map/cameras.json so two runs (before and after a change) use
# identical transforms. Two things are simpler than in the PowerShell version: the arguments are
# built with jq instead of string escapes, and the image needs no base64 surgery at all because
# Tools/mcp.py already writes the decoded image next to --out-file.
#
# PATH NOTE: jq and python here are native Windows binaries, not cygwin ones. They do not understand
# /c/Users/... paths, so every path handed to them goes through cygpath -w (gotcha #151). The cygwin
# tools from Git's usr/bin (sed, grep, rm, wc) accept either form.
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

CAMERAS="${1:-$LXJ_ROOT/Assets/Map/cameras.json}"
OUT_DIR="${2:-$LXJ_ROOT/Saved/Screenshots}"

[ -f "$CAMERAS" ] || die "camera list not found: $CAMERAS"
command -v jq >/dev/null 2>&1 || die "jq is missing (run Tools/doctor.sh)"
[ -n "${LXJ_PY:-}" ] || die "no python found (run Tools/doctor.sh)"
mkdir -p "$OUT_DIR"

CAMERAS_WIN="$(cygpath -w "$CAMERAS")"
COUNT="$(jq '.cameras | length' "$CAMERAS_WIN")"
[ "$COUNT" -gt 0 ] || die "no cameras in $CAMERAS"
log "capturing $COUNT camera(s) -> $OUT_DIR"

ARGS_FILE="$LXJ_ROOT/Saved/mcp_args.json"
MCP_PY="$(cygpath -w "$LXJ_ROOT/Tools/mcp.py")"
OK=0
FAIL=0

for INDEX in $(seq 0 $((COUNT - 1))); do
    NAME="$(jq -r ".cameras[$INDEX].name" "$CAMERAS_WIN")"
    # Gotcha 118: the wrapper has no defaults, and these six are the real fields; maxLabelDistance=0
    # is what actually hides the actor labels in the frame.
    jq -n --argjson i "$INDEX" --slurpfile list "$CAMERAS_WIN" '
        $list[0].cameras[$i] as $c | {
            captureTransform: {
                location: {x: $c.x, y: $c.y, z: $c.z},
                rotation: {pitch: $c.pitch, yaw: $c.yaw, roll: 0}
            },
            annotations: {
                gridSpacing: 0, gridExtent: 0, gridHeight: 0,
                maxLabelDistance: 0, classFilter: null, maxLabels: 0
            }
        }' >"$ARGS_FILE"

    TXT="$OUT_DIR/cam_${NAME}.txt"
    PNG="$OUT_DIR/cam_${NAME}.png"
    rm -f "$PNG"
    if "$LXJ_PY" "$MCP_PY" \
        --toolset "EditorToolset.EditorAppToolset" --tool "CaptureViewport" \
        --args-file "$(cygpath -w "$ARGS_FILE")" --out-file "$(cygpath -w "$TXT")" >/dev/null 2>&1 \
        && [ -f "$PNG" ]; then
        rm -f "$TXT"
        OK=$((OK + 1))
        log "  ok   cam_${NAME}.png ($(wc -c <"$PNG") bytes)"
    else
        FAIL=$((FAIL + 1))
        log "  FAIL cam_${NAME}"
    fi
done

log "cameras: $OK ok, $FAIL failed"
[ "$FAIL" -eq 0 ] || exit 1
exit 0
