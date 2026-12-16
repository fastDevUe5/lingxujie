#!/usr/bin/env bash
# Import the female creation parts library and the corrected male hair 11-13 through the official
# pythonscript commandlet. The GUI editor must be closed (batch import rule for >12 assets).
#
#   bash Tools/import_creation_libraries.sh
# Expects the glTFs to exist: py Tools/export_creation_parts.py --library female
#                              py Tools/export_creation_parts.py --library male --only m_hair_11,m_hair_12,m_hair_13
# Prints FEMALE_LIBRARY_IMPORT: PASS and MALE_HAIR_IMPORT: PASS.
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
mkdir -p "$LOG_DIR"

if editor_running; then
    die "UnrealEditor is running; close it before the commandlet import (>12 assets must not be imported in the GUI)"
fi

run_import() {
    local label="$1"
    local script="$2"
    local log_file="$LOG_DIR/$3"
    log "running $label ($script)"
    set +e
    "$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=pythonscript \
        -script="$(cygpath -w "$LXJ_ROOT/$script")" \
        -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$log_file" 2>&1
    local code=$?
    set -e
    grep -E 'CREATION_PARTS_BUILD|FATAL|Error:|Exception' "$log_file" | tail -8 || true
    if [ "$code" -ne 0 ] || ! grep -q 'CREATION_PARTS_BUILD: PASS' "$log_file"; then
        log "$label: FAILED (exit $code, log $log_file)"
        exit 1
    fi
    log "$label: PASS"
}

run_import "FEMALE_LIBRARY_IMPORT" "Tools/import_creation_female.py" "creation_female_import.log"
run_import "MALE_HAIR_IMPORT" "Tools/import_creation_male_hair.py" "creation_male_hair_import.log"
log "all creation library imports passed"
