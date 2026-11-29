#!/usr/bin/env bash
# Refuse to push heavy LFS payloads to the remote, so "big files stay local" is a rule, not a habit.
#
#   bash Tools/git_push_guard.sh <remote> <url>      # reads the refs git passes to pre-push on stdin
#
# Installed as .git/hooks/pre-push by Tools/install_hooks.sh, which chains the Git LFS hook after this
# one - the LFS hook must still run, or the objects that ARE allowed would never upload.
#
# Budget (override with environment variables):
#   LXJ_PUSH_MAX_FILE_MB   single LFS file limit, default 20
#   LXJ_PUSH_MAX_TOTAL_MB  whole push limit,      default 50
#
# Exit 0 = push may continue; 1 = blocked. The estimate counts every LFS object whose pointer is
# changed by the commits being pushed; git-lfs itself still skips objects the remote already has.
#
# Keep this file ASCII-only.

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
source "$HERE/env.sh"
cd "$LXJ_ROOT"

MAX_FILE_MB="${LXJ_PUSH_MAX_FILE_MB:-20}"
MAX_TOTAL_MB="${LXJ_PUSH_MAX_TOTAL_MB:-50}"
MAX_TOTAL_KB=$((MAX_TOTAL_MB * 1024))

ZERO="0000000000000000000000000000000000000000"
TOTAL_KB=0
BLOCKED=0
REPORT=()

while read -r LOCAL_REF LOCAL_SHA REMOTE_REF REMOTE_SHA; do
    [ -n "${LOCAL_SHA:-}" ] || continue
    case "$LOCAL_SHA" in "$ZERO") continue ;; esac

    if [ "$REMOTE_SHA" = "$ZERO" ] || [ -z "${REMOTE_SHA:-}" ]; then
        RANGE="$LOCAL_SHA"
    else
        RANGE="$REMOTE_SHA..$LOCAL_SHA"
    fi

    # LFS-tracked paths changed by the commits in this push.
    while read -r PATH_IN_REPO; do
        [ -n "$PATH_IN_REPO" ] || continue
        POINTER=$(git show "$LOCAL_SHA:$PATH_IN_REPO" 2>/dev/null) || continue
        case "$POINTER" in
            "version https://git-lfs"*) ;;
            *) continue ;;   # a normal text file wearing an LFS-tracked name
        esac
        SIZE_BYTES=$(printf '%s\n' "$POINTER" | sed -n 's/^size \([0-9]*\)$/\1/p')
        [ -n "$SIZE_BYTES" ] || continue
        SIZE_KB=$((SIZE_BYTES / 1024))
        TOTAL_KB=$((TOTAL_KB + SIZE_KB))
        LINE=$(printf '  %-52s %6d KB' "$PATH_IN_REPO" "$SIZE_KB")
        if [ "$SIZE_KB" -gt $((MAX_FILE_MB * 1024)) ]; then
            LINE="$LINE   <-- over ${MAX_FILE_MB} MB"
            BLOCKED=1
        fi
        REPORT+=("$LINE")
    done < <(git diff --name-only "$RANGE" 2>/dev/null | sort -u)
done

if [ "${#REPORT[@]}" -gt 0 ]; then
    echo "== LFS payload in this push ==" >&2
    printf '%s\n' "${REPORT[@]}" >&2
    echo "   total ${TOTAL_KB} KB (budget ${MAX_TOTAL_MB} MB, per file ${MAX_FILE_MB} MB)" >&2
fi

if [ "$TOTAL_KB" -gt "$MAX_TOTAL_KB" ]; then
    echo "   BLOCKED: over the ${MAX_TOTAL_MB} MB budget" >&2
    BLOCKED=1
fi

if [ "$BLOCKED" -eq 1 ]; then
    cat >&2 <<'MESSAGE'

   The push was blocked on purpose: this project keeps heavy files locally and sends the remote only
   the core (text, source, docs). Options:
     1. push only the commits that matter (git push origin <sha>:main) - the likely intent
     2. raise the budget for one push: LXJ_PUSH_MAX_TOTAL_MB=500 git push ...
     3. skip the guard entirely: git push --no-verify
MESSAGE
    exit 1
fi

exit 0
