#!/usr/bin/env bash
# Build the L_Login fixed map-94 scene (2 textured planes + animated login_mang + LoginSceneCamera)
# through the official pythonscript commandlet.  The builder imports >12 assets (3 textures, 3
# masters, 3 MICs, 2 static meshes, skeletal mesh + anim), so the GUI editor must be closed.
#
#   bash Tools/build_login_scene94.sh
# Expected (last marker): LOGIN_SCENE94_BUILD: PASS
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
LOG_FILE="$LOG_DIR/login_scene94.log"
mkdir -p "$LOG_DIR"

if editor_running; then
    die "UnrealEditor is running; close it before the login scene 94 commandlet import"
fi

set +e
"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=pythonscript \
    -script="$(cygpath -w "$LXJ_ROOT/Tools/build_login_scene94.py")" \
    -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$LOG_FILE" 2>&1
CODE=$?
set -e

grep -E 'LOGIN-SCENE94|LOGIN_SCENE94_BUILD|FATAL|Error:' "$LOG_FILE" | tail -40 || true
if [ "$CODE" -ne 0 ] || ! grep -q 'LOGIN_SCENE94_BUILD: PASS' "$LOG_FILE"; then
    log "LOGIN_SCENE94_BUILD: FAILED (exit $CODE, log $LOG_FILE)"
    exit 1
fi
log "LOGIN_SCENE94_BUILD: PASS"
