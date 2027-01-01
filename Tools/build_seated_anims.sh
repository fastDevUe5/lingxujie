#!/usr/bin/env bash
# LXJ-770/LXJ-783/LXJ-784: import the 53 select-stage AnimSequences (SelN Before/After/AfterStop/Back plus
# the earlier candidates m288/m136/w288/m041/m037/m042/m002/m040) onto the existing creation skeletons through the official
# pythonscript commandlet.  The batch is >12 assets, so the GUI editor must be closed
# (assets land in /Game/Moxiang/Skeletal/Seated/AnimCN).
#
#   py Tools/prepare_seated_anims.py        # export the glTFs first
#   bash Tools/build_seated_anims.sh        # full commandlet import (GUI editor closed)
# Expected (last marker): SEATED_IMPORT: PASS expected=53 missing=[] wrong_skeleton=[]
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
LOG_FILE="$LOG_DIR/seated_anims.log"
mkdir -p "$LOG_DIR"

if editor_running; then
    die "UnrealEditor is running; close it before the seated-anim commandlet import"
fi

set +e
"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=pythonscript \
    -script="$(cygpath -w "$LXJ_ROOT/Tools/build_seated_anims.py")" \
    -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$LOG_FILE" 2>&1
CODE=$?
set -e

grep -E 'SEATED_IMPORT|FATAL|Error:' "$LOG_FILE" | tail -30 || true
if [ "$CODE" -ne 0 ] || ! grep -q 'SEATED_IMPORT: PASS' "$LOG_FILE"; then
    log "SEATED_IMPORT: FAILED (exit $CODE, log $LOG_FILE)"
    exit 1
fi
log "SEATED_IMPORT: PASS"
