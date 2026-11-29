#!/usr/bin/env bash
# Bucket texture audit: every MX_LZ_* bucket's bound texture is compared pixel by pixel with the
# texture the P1 materials used.
#
#   bash Tools/audit_textures.sh            # reuse exports if they exist, then compare
#   bash Tools/audit_textures.sh --refresh  # re-export both sides first (slower)
#
# Why: the nine acceptance cameras frame none of the small buckets, and a wrong or vertically flipped
# texture keeps the label, the position and the material class - so it survives every label-based
# check. That is exactly how the grass bucket sampled bark while "P1 restored" looked green
# (2026-11-29). This compares the pixels instead of trusting the names.
#
# Exit code = number of buckets whose texture is flipped or different.
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

REFRESH=0
for ARG in "$@"; do
    case "$ARG" in
        --refresh) REFRESH=1 ;;
        -h|--help) sed -n '2,16p' "${BASH_SOURCE[0]}"; exit 0 ;;
        *) die "unknown argument: $ARG" ;;
    esac
done

command -v py >/dev/null 2>&1 || die "py is missing (run Tools/doctor.sh)"
[ -n "${LXJ_IMG_PY:-}" ] || die "no image-capable python found (set LXJ_IMG_PY; see Tools/env.sh)"

INDEX="$LXJ_ROOT/Saved/scratch/bucket_textures/index.json"
if [ "$REFRESH" -eq 1 ] || [ ! -f "$INDEX" ]; then
    if [ "$REFRESH" -eq 1 ]; then
        rm -rf "$LXJ_ROOT/Saved/scratch/bucket_textures"
    fi
    log "exporting bucket textures from the editor (one PNG per side)"
    "$LXJ_ROOT/Tools/uepy.sh" "$LXJ_ROOT/Tools/audit_bucket_textures.py" | tail -3
else
    log "reusing the exports in Saved/scratch/bucket_textures (use --refresh to re-export)"
fi

log "comparing pixels"
set +e
"$LXJ_IMG_PY" "$(cygpath -w "$LXJ_ROOT/Tools/audit_bucket_textures_compare.py")"
STATUS=$?
set -e
log "compare exit code: $STATUS (0 = every compared bucket matches P1)"
exit "$STATUS"
