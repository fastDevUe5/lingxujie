#!/usr/bin/env bash
# Check that the tooling follows the project's rule: Git Bash for the shell layer, Python for logic,
# PowerShell only where a Win32 call is unavoidable.
#
#   "C:\Program Files\Git\bin\bash.exe" Tools/audit_tooling.sh
#
# It reports, per script, whether it is real logic or a thin forwarder, and flags the two things that
# have actually gone wrong here: a .ps1 with non-ASCII bytes (PowerShell 5.1 reads those as ANSI), and
# a .sh that does not source env.sh (so it will hit the /Game or /c/ path traps).
#
# Exit code = number of problems. Keep this file ASCII-only.

set -uo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

cd "$LXJ_ROOT"
PROBLEMS=0
FORWARDERS=0
LOGIC=0
BASH_OK=0

echo "== PowerShell scripts =="
for file in Tools/*.ps1; do
    [ -f "$file" ] || continue
    name="$(basename "$file")"
    nonascii=$(LC_ALL=C grep -c '[^ -~\t]' "$file" 2>/dev/null || true)
    lines=$(wc -l <"$file")

    if grep -q 'bash.exe' "$file" && [ "$lines" -lt 40 ]; then
        kind="forwarder"
        FORWARDERS=$((FORWARDERS + 1))
    else
        kind="logic"
        LOGIC=$((LOGIC + 1))
    fi

    if [ "${nonascii:-0}" -gt 0 ]; then
        printf '  PROBLEM  %-24s %s, %s lines, %s non-ASCII line(s)\n' "$name" "$kind" "$lines" "$nonascii"
        PROBLEMS=$((PROBLEMS + 1))
    else
        printf '  ok       %-24s %s, %s lines\n' "$name" "$kind" "$lines"
    fi
done

echo
echo "== bash scripts =="
for file in Tools/*.sh; do
    [ -f "$file" ] || continue
    name="$(basename "$file")"
    if bash -n "$file" 2>/dev/null; then
        syntax="syntax ok"
    else
        syntax="SYNTAX ERROR"
        PROBLEMS=$((PROBLEMS + 1))
    fi
    if [ "$name" = "env.sh" ] || grep -q 'env.sh' "$file"; then
        source_ok="sources env.sh"
    else
        source_ok="MISSING env.sh"
        PROBLEMS=$((PROBLEMS + 1))
    fi
    printf '  %-8s %-24s %s, %s\n' "$([ "$source_ok" = "sources env.sh" ] && echo ok || echo PROBLEM)" \
        "$name" "$syntax" "$source_ok"
    BASH_OK=$((BASH_OK + 1))
done

echo
echo "== python tools =="
printf '  %s file(s) under Tools/\n' "$(find Tools -maxdepth 1 -name '*.py' | wc -l)"
if [ -n "${LXJ_PY:-}" ]; then
    echo "  engine python: $LXJ_PY"
else
    echo "  PROBLEM: no python found"
    PROBLEMS=$((PROBLEMS + 1))
fi

echo
echo "ps1: $((FORWARDERS + LOGIC)) ($FORWARDERS forwarder, $LOGIC logic) | sh: $BASH_OK"
if [ "$LOGIC" -gt 0 ]; then
    echo "  note: logic .ps1 files are allowed only for Win32 window work (see AGENTS rule 4)"
fi
echo
if [ "$PROBLEMS" -eq 0 ]; then
    echo "RESULT: clean"
else
    echo "RESULT: $PROBLEMS problem(s)"
fi
exit "$PROBLEMS"
