#!/usr/bin/env bash
# Record the hand adjustments made in the editor as persistent deltas.
#
#   bash Tools/capture_tweaks.sh
#
# The builder generates the level; a human then moves a prop, rotates it, or changes a light. Without this
# the next rebuild throws that away. The deltas land in Assets/Map/hand_tweaks.json, which the builder
# applies last, and which is committed - so the adjustment survives, is reviewable in git, and can be
# undone by deleting its entry.
#
# After running: fill in the "note" for each new entry (audit_tweaks fails without one), then commit.
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

TWEAKS="$LXJ_ROOT/Assets/Map/hand_tweaks.json"
BEFORE=""
if [ -f "$TWEAKS" ]; then
    BEFORE=$(git hash-object "$TWEAKS" 2>/dev/null || true)
fi

log "reading the live scene and comparing with Assets/Map/level_snapshot.json"
"$LXJ_ROOT/Tools/uepy.sh" "$LXJ_ROOT/Tools/capture_tweaks.py" | tail -20

[ -f "$TWEAKS" ] || die "no tweak file was written to $TWEAKS"

AFTER=$(git hash-object "$TWEAKS" 2>/dev/null || true)
if [ -n "$BEFORE" ] && [ "$BEFORE" = "$AFTER" ]; then
    log "the recorded deltas did not change"
else
    log "deltas written - review with: git diff Assets/Map/hand_tweaks.json"
fi

log "checking the file"
py "$(cygpath -w "$LXJ_ROOT/Tools/audit_tweaks.py")"
