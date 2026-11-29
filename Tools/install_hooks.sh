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

# Second hook: pre-commit runs the workflow audit. The three habits that cost time on 2026-11-29 (killing the
# editor instead of Live Coding, passing code as a string, invoking RunGame.ps1) were "fixed" by prose in
# AGENTS.md, and prose only holds until the next session forgets. This blocks the commit instead of asking
# anyone to remember. Skip it deliberately with `git commit --no-verify` and say why in the message.
COMMIT_HOOK="$HOOK_DIR/pre-commit"
cat >"$COMMIT_HOOK" <<'PRECOMMIT'
#!/bin/sh
# Installed by Tools/install_hooks.sh - refuses a commit that reintroduces a banned workflow.
REPO_ROOT=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
if [ -f "$REPO_ROOT/Tools/preflight.py" ]; then
    OUTPUT=$(cd "$REPO_ROOT" && bash -c 'source Tools/env.sh >/dev/null 2>&1; py Tools/preflight.py' 2>&1)
    if [ $? -ne 0 ]; then
        echo "$OUTPUT" | tail -12
        echo
        echo "pre-commit: preflight failed (log or workflow) - fix the above, or commit with --no-verify and say why."
        exit 1
    fi
fi
exit 0
PRECOMMIT

chmod +x "$COMMIT_HOOK"
log "installed $COMMIT_HOOK (blocks commits that stop the editor / pass code as a string / skip Live Coding)"
