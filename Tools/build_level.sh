#!/usr/bin/env bash
# Regenerate /Game/Maps/LingXuJie from Tools/build_level.py. The editor must be closed.
#
#   "C:\Program Files\Git\bin\bash.exe" Tools/build_level.sh
#
# Regenerating the level clears every actor first (build_level.ensure_empty_level), so anything that
# lives only in the .umap is gone afterwards. The build itself prints the manifest diff that names
# what did not come back - read those "MANIFEST: LOST" lines before doing anything else
# (NEXT-SESSION 282/283).
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LEVELGEN="$LXJ_ROOT/Tools/build_level.py"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
LEVEL_LOG="$LOG_DIR/levelgen.log"

[ -f "$PROJECT" ] || die "project not found: $PROJECT"
[ -f "$LEVELGEN" ] || die "generator not found: $LEVELGEN"
mkdir -p "$LOG_DIR"

if editor_running; then
    die "UnrealEditor is running; close it first (PIE/editor holds the level and the level cannot be rebuilt)"
fi

log "generating /Game/Maps/LingXuJie"
set +e
"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=pythonscript -script="$(cygpath -w "$LEVELGEN")" \
    -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$LEVEL_LOG" 2>&1
LEVEL_EXIT=$?
set -e

grep -E 'LogPython: \[LingXuJie\]|Exception|Error:' "$LEVEL_LOG" | tail -30 || true
log "levelgen exit code: $LEVEL_EXIT (log: $LEVEL_LOG)"

LOST=$(grep -c 'MANIFEST: LOST' "$LEVEL_LOG" || true)
if [ "${LOST:-0}" -gt 0 ]; then
    log "WARNING: the rebuild dropped actors - read the MANIFEST: LOST lines above"
fi

exit "$LEVEL_EXIT"
