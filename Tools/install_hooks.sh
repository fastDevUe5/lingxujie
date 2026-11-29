#!/usr/bin/env bash
# Install the pre-push guard without breaking Git LFS.
#
#   bash Tools/install_hooks.sh
#
# Git runs exactly one pre-push hook, and `git lfs install` owns it (it uploads the LFS objects). This
# renames that hook to pre-push.lfs and writes a wrapper that runs the budget guard first, then hands
# stdin and arguments to the LFS hook. Running it twice is safe.
#
# The hooks live in .git/hooks, which is not tracked, so a fresh clone needs this run once.
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"
cd "$LXJ_ROOT"

HOOK_DIR=".git/hooks"
GUARD="Tools/git_push_guard.sh"
LFS_HOOK="$HOOK_DIR/pre-push.lfs"
HOOK="$HOOK_DIR/pre-push"

[ -d "$HOOK_DIR" ] || die "no $HOOK_DIR - not a git repository?"
[ -f "$GUARD" ] || die "no $GUARD"

# First run: the existing pre-push is Git LFS's. Keep it, do not delete it.
if [ -f "$HOOK" ] && ! grep -q "git_push_guard" "$HOOK" 2>/dev/null; then
    mv "$HOOK" "$LFS_HOOK"
    log "kept the Git LFS hook as $LFS_HOOK"
fi

cat >"$HOOK" <<'WRAPPER'
#!/bin/sh
# Installed by Tools/install_hooks.sh - runs the LFS push-budget guard, then the Git LFS hook.
# Blocks a push whose LFS payload is over budget, so heavy files stay local (NEXT-SESSION 301).
STDIN_FILE=$(mktemp) || exit 1
cat >"$STDIN_FILE"

REPO_ROOT=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
if ! bash "$REPO_ROOT/Tools/git_push_guard.sh" "$@" <"$STDIN_FILE"; then
    rm -f "$STDIN_FILE"
    exit 1
fi

STATUS=0
if [ -x "$REPO_ROOT/.git/hooks/pre-push.lfs" ]; then
    "$REPO_ROOT/.git/hooks/pre-push.lfs" "$@" <"$STDIN_FILE" || STATUS=$?
fi
rm -f "$STDIN_FILE"
exit $STATUS
WRAPPER

chmod +x "$HOOK"
log "installed $HOOK (guard budget: ${LXJ_PUSH_MAX_TOTAL_MB:-50} MB total, ${LXJ_PUSH_MAX_FILE_MB:-20} MB per file)"
