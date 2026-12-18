#!/usr/bin/env bash
# LXJ-513/LXJ-520: import the 14 creation-preview weapon models + 7 materials through the official
# pythonscript commandlet. The GUI editor must be closed (batch import rule for >12 assets).
#
#   bash Tools/import_creation_weapons.sh
# Expects the mirrored glTFs: py Tools/export_creation_weapons.py
# Prints CREATION_WEAPONS_BUILD: PASS (14/14) and CREATION_WEAPONS_IMPORT: PASS.
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
LOG_FILE="$LOG_DIR/creation_weapons_import.log"
mkdir -p "$LOG_DIR"

if editor_running; then
    die "UnrealEditor is running; close it before the commandlet import (>12 assets must not be imported in the GUI)"
fi

log "running WEAPON_IMPORT (Tools/import_creation_weapons.py)"
set +e
"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=pythonscript \
    -script="$(cygpath -w "$LXJ_ROOT/Tools/import_creation_weapons.py")" \
    -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$LOG_FILE" 2>&1
code=$?
set -e
grep -E 'CREATION_WEAPONS_BUILD|CREATION_WEAPONS_INPUTS|FATAL|Error:|Exception' "$LOG_FILE" | tail -12 || true
if [ "$code" -ne 0 ] || ! grep -q 'CREATION_WEAPONS_BUILD: PASS' "$LOG_FILE"; then
    log "WEAPON_IMPORT: FAILED (exit $code, log $LOG_FILE)"
    exit 1
fi
log "CREATION_WEAPONS_IMPORT: PASS (log $LOG_FILE)"
