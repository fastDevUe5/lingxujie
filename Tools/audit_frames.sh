#!/usr/bin/env bash
# Visual regression over the city: a fixed grid of viewpoints, compared with a baseline.
#
#   bash Tools/audit_frames.sh                # capture now and compare with the baseline
#   bash Tools/audit_frames.sh --baseline     # (re)capture the baseline - only when the scene is known good
#
# Why a grid and not one frame per bucket: the city is merged by texture, so a bucket's bounds span the
# whole map and every bucket actor sits at the origin (geometry baked in world space). Framing on a
# bucket produced landscape postcards in which breaking the grass texture moved the frame less than the
# idle noise. A grid depends on no mesh bounds; the comparison is baseline-relative, so it catches a wall
# gone, a material black, or half the city missing (NEXT-SESSION 305).
#
# What it does not catch: which texture a material samples. Tools/audit_textures.sh compares the 96
# bucket textures pixel by pixel, and the save-time validators refuse a wrong binding.
#
# Exit code = number of viewpoints that differ beyond the limits (see Tools/compare_frames.py).
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

BASELINE=0
for ARG in "$@"; do
    case "$ARG" in
        --baseline) BASELINE=1 ;;
        -h|--help) sed -n '2,17p' "${BASH_SOURCE[0]}"; exit 0 ;;
        *) die "unknown argument: $ARG" ;;
    esac
done

[ -n "${LXJ_IMG_PY:-}" ] || die "no image-capable python (see Tools/env.sh LXJ_IMG_PY)"
GRID="$LXJ_ROOT/Assets/Map/viewgrid.json"
[ -f "$GRID" ] || die "no view grid - run: py Tools/city_views.py"

if [ "$BASELINE" -eq 1 ]; then
    log "capturing the baseline from $GRID"
    "$LXJ_ROOT/Tools/uepy.sh" "$LXJ_ROOT/Tools/render_clean.py" | tail -1
    trap '"$LXJ_ROOT/Tools/uepy.sh" "$LXJ_ROOT/Tools/render_restore.py" >/dev/null 2>&1 || true' EXIT
    bash "$LXJ_ROOT/Tools/capture_cameras.sh" "$GRID" "$LXJ_ROOT/Saved/frames/baseline" | tail -1
    log "baseline written to Saved/frames/baseline"
    exit 0
fi

log "capturing the grid"
# Quiet rendering while capturing: Epic's Screenshot Comparison Tool does the same with "Disable Noisy
# Rendering Features" (anti-aliasing, motion blur, reflections, eye adaptation, contact shadows) because
# those features are exactly what makes an unchanged scene differ from itself (NEXT-SESSION 309).
"$LXJ_ROOT/Tools/uepy.sh" "$LXJ_ROOT/Tools/render_clean.py" | tail -1
trap '"$LXJ_ROOT/Tools/uepy.sh" "$LXJ_ROOT/Tools/render_restore.py" >/dev/null 2>&1 || true' EXIT
bash "$LXJ_ROOT/Tools/capture_cameras.sh" "$GRID" "$LXJ_ROOT/Saved/frames/current" | tail -1
log "comparing with the baseline"
set +e
"$LXJ_IMG_PY" "$(cygpath -w "$LXJ_ROOT/Tools/compare_frames.py")"
STATUS=$?
set -e
log "compare exit code: $STATUS (0 = every viewpoint matches)"
exit "$STATUS"
