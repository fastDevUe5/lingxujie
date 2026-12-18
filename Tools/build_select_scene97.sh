#!/usr/bin/env bash
# Build L_CharSelect from the fixed client's map 97 static architecture through the official
# pythonscript commandlet: imports 18 textures + 18 meshes + 18 material instances (>12 assets),
# places the 18 arch actors, 4 daylight actors and the camera, then saves /Game/Maps/L_CharSelect.
# The GUI editor must be closed while the commandlet runs.
#
#   bash Tools/build_select_scene97.sh
# Expected (last marker): SELECT_SCENE97_BUILD: PASS
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
LOG_FILE="$LOG_DIR/select_scene97.log"
mkdir -p "$LOG_DIR"

if editor_running; then
    die "UnrealEditor is running; close it before the L_CharSelect 97 scene commandlet"
fi

set +e
"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=pythonscript \
    -script="$(cygpath -w "$LXJ_ROOT/Tools/build_select_scene97.py")" \
    -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$LOG_FILE" 2>&1
CODE=$?
set -e

grep -E 'SELECT_SCENE97_BUILD|SELECT_SCENE97:|FATAL|Error:' "$LOG_FILE" | tail -30 || true
if [ "$CODE" -ne 0 ] || ! grep -q 'SELECT_SCENE97_BUILD: PASS' "$LOG_FILE"; then
    log "SELECT_SCENE97_BUILD: FAILED (exit $CODE, log $LOG_FILE)"
    exit 1
fi
log "SELECT_SCENE97_BUILD: PASS"
