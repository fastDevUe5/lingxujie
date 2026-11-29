#!/usr/bin/env bash
# Check that the tooling follows the project's rule: Git Bash for the shell layer, Python for logic
# through the single `py` entry point, PowerShell only where a Win32 call is unavoidable.
#
#   "C:\Program Files\Git\bin\bash.exe" Tools/audit_tooling.sh
#
# It reports, per script, whether it is real logic or a thin forwarder, and flags what has actually
# gone wrong here: a .ps1 with non-ASCII bytes (PowerShell 5.1 reads those as ANSI), a .sh that does
# not source env.sh (so it will hit the /Game or /c/ path traps), and a .sh that calls bare `python`
# instead of `py` (three interpreters live on this machine and only one is the right one).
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
for file in Tools/*.sh Tools/bin/*; do
    [ -f "$file" ] || continue
    name="$(basename "$file")"
    if bash -n "$file" 2>/dev/null; then
        syntax="syntax ok"
    else
        syntax="SYNTAX ERROR"
        PROBLEMS=$((PROBLEMS + 1))
    fi
    if [ "$name" = "env.sh" ] || grep -q 'env.sh' "$file"; then
        source_ok=1
    else
        source_ok=0
        PROBLEMS=$((PROBLEMS + 1))
    fi
    # Bare `python` in a script means whichever interpreter PATH happens to offer. Only flag it in
    # command position (start of line, after a pipe/semicolon/&&/$( ), never inside comments or text.
    if awk '
        /^[[:space:]]*#/ { next }
        /(^|[|;]|&&|\$\()[[:space:]]*python3?([[:space:]]|$)/ { found = 1 }
        END { exit(found ? 0 : 1) }
    ' "$file"; then
        bare=1
        PROBLEMS=$((PROBLEMS + 1))
    else
        bare=0
    fi
    status="ok"
    notes="$syntax, sources env.sh, uses py"
    if [ "$source_ok" -eq 0 ]; then
        status="PROBLEM"; notes="$syntax, MISSING env.sh"
    elif [ "$bare" -eq 1 ]; then
        status="PROBLEM"; notes="$syntax, calls bare python instead of py"
    fi
    printf '  %-8s %-24s %s\n' "$status" "$name" "$notes"
    BASH_OK=$((BASH_OK + 1))
done

echo
echo "== python entry point =="
if [ -x "$LXJ_ROOT/Tools/bin/py" ]; then
    echo "  ok       Tools/bin/py -> $("$LXJ_ROOT/Tools/bin/py" -V 2>&1)"
else
    echo "  PROBLEM  Tools/bin/py is missing or not executable"
    PROBLEMS=$((PROBLEMS + 1))
fi
if [ -n "${LXJ_PY:-}" ] && [ -x "${LXJ_PY}" ]; then
    echo "  ok       LXJ_PY = $LXJ_PY"
else
    echo "  PROBLEM  no usable LXJ_PY"
    PROBLEMS=$((PROBLEMS + 1))
fi
printf '  %s .py file(s) under Tools/\n' "$(find Tools -maxdepth 1 -name '*.py' | wc -l)"

echo
echo "ps1: $((FORWARDERS + LOGIC)) ($FORWARDERS forwarder, $LOGIC logic) | sh: $BASH_OK"
if [ "$LOGIC" -gt 0 ]; then
    echo "  note: logic .ps1 files are allowed only for Win32 window work (see AGENTS rule 4)"
fi

# Guard the workflow itself: no script may stop the editor, pass code as a string, or skip the Live Coding
# path. Those three cost real time on 2026-11-29 and were fixed by sentences in AGENTS.md; sentences do not
# hold, this check does. Proven by a deliberate violation: a script containing a taskkill for UnrealEditor is
# reported as one problem.
echo
py "$(cygpath -w "$LXJ_ROOT/Tools/audit_workflow.py")" || true
WORKFLOW_PROBLEMS=$(py "$(cygpath -w "$LXJ_ROOT/Tools/audit_workflow.py")" 2>/dev/null | sed -n 's/^RESULT: \([0-9]*\) .*/\1/p' | tail -1)
PROBLEMS=$((PROBLEMS + ${WORKFLOW_PROBLEMS:-0}))

echo
if [ "$PROBLEMS" -eq 0 ]; then
    echo "RESULT: clean"
else
    echo "RESULT: $PROBLEMS problem(s)"
fi
exit "$PROBLEMS"
