#!/usr/bin/env bash
# LXJ-524: repair the 7 L_CharMake animated-prop MICs (M_LZ_103_PROP_*) via the official
# pythonscript commandlet: set used_with_skeletal_mesh, recompile and save. The GUI editor must
# be closed (same rule as the other asset-saving commandlets).
#
#   bash Tools/fix_creation_prop_material_usage.sh
# Expected (first run): CHARMAKE_PROP_MATERIAL_USAGE: PASS assets=7 missing_before=7 changed=7 problems=0
# Expected (rerun):     CHARMAKE_PROP_MATERIAL_USAGE: PASS assets=7 missing_before=0 changed=0 problems=0
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
LOG_FILE="$LOG_DIR/charmake_prop_material_usage.log"
mkdir -p "$LOG_DIR"

if editor_running; then
    die "UnrealEditor is running; close it before the prop-material-usage commandlet"
fi

set +e
"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=pythonscript \
    -script="$(cygpath -w "$LXJ_ROOT/Tools/fix_creation_prop_material_usage.py")" \
    -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$LOG_FILE" 2>&1
CODE=$?
set -e

grep -E 'CHARMAKE_PROP_MATERIAL_USAGE|FATAL|Error:' "$LOG_FILE" | tail -20 || true
if [ "$CODE" -ne 0 ] || ! grep -q 'CHARMAKE_PROP_MATERIAL_USAGE: PASS' "$LOG_FILE"; then
    log "CHARMAKE_PROP_MATERIAL_USAGE: FAILED (exit $CODE, log $LOG_FILE)"
    exit 1
fi
log "CHARMAKE_PROP_MATERIAL_USAGE: PASS"
