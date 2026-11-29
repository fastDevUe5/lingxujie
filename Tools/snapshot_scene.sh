#!/usr/bin/env bash
# Write the scene down as text and commit it, so the level has a history that git can diff.
#
#   bash Tools/snapshot_scene.sh               write Assets/Map/level_snapshot.json and commit it
#   bash Tools/snapshot_scene.sh --no-commit   only write the file (inspect before committing)
#
# Why: Content/ is deliberately not in git, so a rebuild could change the level with no record in version
# control - the manifest lives in Saved/, which git ignores (2026-11-29). A text snapshot of every actor
# (label, class, position, material, resolved texture, light numbers) gives git what it is good at:
#
#   git diff HEAD~1 -- Assets/Map/level_snapshot.json    # exactly what the scene lost or changed
#
# The editor must be running: the snapshot is read from the live level through run_python.
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

COMMIT=1
FORCE=0
for ARG in "$@"; do
    case "$ARG" in
        --no-commit) COMMIT=0 ;;
        --force) FORCE=1 ;;
        -h|--help) sed -n '2,16p' "${BASH_SOURCE[0]}"; exit 0 ;;
        *) die "unknown argument: $ARG" ;;
    esac
done

SNAPSHOT="$LXJ_ROOT/Assets/Map/level_snapshot.json"
mkdir -p "$LXJ_ROOT/Assets/Map"

log "reading the level from the running editor"
"$LXJ_ROOT/Tools/uepy.sh" "$LXJ_ROOT/Tools/scene_snapshot.py" | tail -3

[ -f "$SNAPSHOT" ] || die "no snapshot written to $SNAPSHOT"

if [ "$COMMIT" -eq 0 ]; then
    log "--no-commit: wrote $SNAPSHOT"
    exit 0
fi

cd "$LXJ_ROOT"
# Two files go in together, because they answer two different questions:
#   Assets/Map/level_snapshot.json  - what the scene looked like (text, so git can diff it)
#   Content/Maps/LingXuJie.umap     - the scene itself (467 KB, LFS), so restoring is a checkout
# The level file's bytes change on every save (package GUIDs), so it is only committed when the snapshot
# says the scene really changed. `git status --porcelain` covers both modified and untracked files.
LEVEL_FILE="Content/Maps/LingXuJie.umap"
if [ "$FORCE" -eq 0 ] && [ -z "$(git status --porcelain -- "Assets/Map/level_snapshot.json")" ]; then
    log "scene unchanged since the last snapshot, nothing to commit (--force overrides)"
    exit 0
fi

ACTORS=$(grep -c '"label":' "$SNAPSHOT" || true)
git add "Assets/Map/level_snapshot.json"
if [ -f "$LEVEL_FILE" ]; then
    git add "$LEVEL_FILE"
fi
git commit -m "Scene snapshot: $ACTORS actors" \
    -m "Assets/Map/level_snapshot.json is the readable diff; $LEVEL_FILE is the restorable file (LFS)." >/dev/null
log "committed scene snapshot ($ACTORS actors): $(git log --oneline -1)"
