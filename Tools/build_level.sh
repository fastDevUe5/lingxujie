#!/usr/bin/env bash
# Regenerate /Game/Maps/LingXuJie from Tools/build_level.py. The editor must be closed.
#
#   bash Tools/build_level.sh                  rebuild, and fail if the rebuild dropped actors
#   bash Tools/build_level.sh --check-manifest only check the last rebuild's manifest result
#   bash Tools/build_level.sh --allow-lost     rebuild even if actors are reported lost
#
# Regenerating the level clears every actor first (build_level.ensure_empty_level), so anything that
# lives only in the .umap is gone afterwards. level_manifest.py compares the level before the wipe
# with the level after the build and writes Saved/level_manifest_lost.json when labels did not come
# back. This script gates on that file: a rebuild that drops actors exits 3 instead of printing a
# warning nobody reads (NEXT-SESSION 282/283, and the reason it exists: three separate tools were
# silently dropping actors on every rebuild on 2026-11-29).
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LEVELGEN="$LXJ_ROOT/Tools/build_level.py"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
LEVEL_LOG="$LOG_DIR/levelgen.log"
LOST_FILE="$LXJ_ROOT/Saved/level_manifest_lost.json"

ALLOW_LOST=0
CHECK_ONLY=0
for ARG in "$@"; do
    case "$ARG" in
        --allow-lost) ALLOW_LOST=1 ;;
        --check-manifest) CHECK_ONLY=1 ;;
        -h|--help) sed -n '2,18p' "${BASH_SOURCE[0]}"; exit 0 ;;
        *) die "unknown argument: $ARG" ;;
    esac
done

check_manifest() {
    if [ ! -f "$LOST_FILE" ]; then
        log "manifest: nothing lost"
        return 0
    fi
    local count
    count=$(grep -c '"label":' "$LOST_FILE" || true)
    log "manifest: THE REBUILD DROPPED $count actor(s)"
    grep '"label":' "$LOST_FILE" | head -10 | sed 's/^[[:space:]]*/  /' || true
    log "full list: $LOST_FILE"
    if [ "$ALLOW_LOST" -eq 1 ]; then
        log "--allow-lost given, continuing with the loss recorded"
        return 0
    fi
    log "fix the builder (or pass --allow-lost if the deletion is intended)"
    return 1
}

if [ "$CHECK_ONLY" -eq 1 ]; then
    check_manifest || exit 3
    exit 0
fi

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

if [ "$LEVEL_EXIT" -ne 0 ]; then
    exit "$LEVEL_EXIT"
fi

# A rebuild that drops actors is a failure, not a note.
check_manifest || exit 3

# Hand-tweak deltas are applied last, so a bad entry consciously wins over the builder. That is the
# point of the mechanism, and it is also why the file is audited here: a stale label or an allowed-field
# typo must stop the build instead of quietly taking effect (NEXT-SESSION 308).
if ! py "$(cygpath -w "$LXJ_ROOT/Tools/audit_tweaks.py")"; then
    log "tweaks: Assets/Map/hand_tweaks.json is invalid - fix it before rebuilding"
    exit 4
fi
STALE_FILE="$LXJ_ROOT/Saved/hand_tweaks_stale.json"
if [ -f "$STALE_FILE" ]; then
    STALE_COUNT=$(grep -c '"label":' "$STALE_FILE" || true)
    log "tweaks: $STALE_COUNT delta(s) sit on a moved baseline - read the TWEAKS lines in $LEVEL_LOG"
fi

# An appearance change keeps the actor, so it is not a failure - but it must be seen, because it is how
# the grass bucket sampled bark while every label and camera check passed (2026-11-29).
CHANGED_FILE="$LXJ_ROOT/Saved/level_manifest_changed.json"
if [ -f "$CHANGED_FILE" ]; then
    CHANGED_COUNT=$(grep -c '"label":' "$CHANGED_FILE" || true)
    log "manifest: $CHANGED_COUNT actor(s) CHANGED appearance (material/texture/light)"
    grep '"label":' "$CHANGED_FILE" | head -5 | sed 's/^[[:space:]]*/  /' || true
    log "read the CHANGED lines in $LEVEL_LOG; the full list is $CHANGED_FILE"
fi
exit 0
