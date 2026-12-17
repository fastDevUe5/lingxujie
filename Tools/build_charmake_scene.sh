#!/usr/bin/env bash
# Build the L_CharMake 103 scene (20 arch groups + flat terrain + 36 login props) through the
# official pythonscript commandlet.  The scene builder imports the 103 arch meshes + prop glTF
# meshes + material instances (>12 assets), so the GUI editor must be closed. The GUI can re-run
# the builder afterwards for placement-only iterations (assets are reused, never deleted).
#
#   bash Tools/build_charmake_scene.sh
# Expected (last marker): CHARMAKE_SCENE_BUILD: PASS
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
LOG_FILE="$LOG_DIR/charmake_scene.log"
mkdir -p "$LOG_DIR"

if editor_running; then
    die "UnrealEditor is running; close it before the creation-scene commandlet import"
fi

set +e
"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=pythonscript \
    -script="$(cygpath -w "$LXJ_ROOT/Tools/build_creation_scene.py")" \
    -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$LOG_FILE" 2>&1
CODE=$?
set -e

grep -E 'CHARMAKE-SCENE|CHARMAKE_SCENE_BUILD|FATAL|Error:' "$LOG_FILE" | tail -30 || true
if [ "$CODE" -ne 0 ] || ! grep -q 'CHARMAKE_SCENE_BUILD: PASS' "$LOG_FILE"; then
    log "CHARMAKE_SCENE_BUILD: FAILED (exit $CODE, log $LOG_FILE)"
    exit 1
fi
log "CHARMAKE_SCENE_BUILD: PASS"
