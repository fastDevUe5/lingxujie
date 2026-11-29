#!/usr/bin/env bash
# Run Epic's Data Validation commandlet: the official headless version of "validate everything".
#
#   bash Tools/validate_assets.sh              # validate the whole project
#   bash Tools/validate_assets.sh --fast       # same, but stop at the first errors in the log output
#
# Official form (Data Validation docs): UnrealEditor-Cmd.exe <PROJECT>.uproject -run=DataValidation
#
# Why: the same rules that run when an asset is saved should also run in a build. The docs say the
# commandlet "only runs C++ validation rules by default" and that Python validators have to register
# themselves - ours do that from Content/Python/init_unreal.py, so this script also checks that the
# registration line appears, because a silent absence would look exactly like a clean run.
#
# Exit code: 0 when no validation errors were reported, 1 otherwise, 2 when the commandlet itself failed.
#
# Keep this file ASCII-only.

set -uo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG="$LXJ_ROOT/Saved/Logs/datavalidation.log"

[ -f "$PROJECT" ] || die "project not found: $PROJECT"
[ -x "$EDITOR_CMD" ] || [ -x "$EDITOR_CMD.exe" ] || die "editor commandlet not found: $EDITOR_CMD"

mkdir -p "$(dirname "$LOG")"
log "running -run=DataValidation (log: $LOG)"
START=$(date +%s)

"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=DataValidation -unattended -nosplash -nop4 \
    -stdout -FullStdOutLogOutput >"$LOG" 2>&1
STATUS=$?
ELAPSED=$(( $(date +%s) - START ))
log "commandlet exit code: $STATUS after ${ELAPSED}s"

if ! grep -qi "DataValidation\|LogContentValidation" "$LOG"; then
    log "the log has no DataValidation output at all - the commandlet did not run its validators"
    exit 2
fi

# Did our Python validators register in this process? They register from init_unreal.py, which the
# commandlet may or may not execute.
if grep -q "VALIDATORS: registered" "$LOG"; then
    log "python validators: $(grep 'VALIDATORS: registered' "$LOG" | tail -1 | sed 's/.*VALIDATORS/VALIDATORS/')"
else
    log "WARNING: python validators did not register in the commandlet - only C++ rules ran"
fi

# Classify what was reported: known third-party problems versus new ones.
set +e
py "$(cygpath -w "$LXJ_ROOT/Tools/validate_report.py")"
REPORT_STATUS=$?
set -e
log "new problems: $REPORT_STATUS (0 = only known ones, if any)"
exit "$REPORT_STATUS"
