#!/usr/bin/env bash
# Report the toolchain this project relies on, so "it worked yesterday" has an answer.
#
#   "C:\Program Files\Git\bin\bash.exe" Tools/doctor.sh
#
# Every line is either OK with a version or MISSING with where it was expected. Exit code is the
# number of missing required tools, so a caller can gate on it.
#
# Keep this file ASCII-only.

set -uo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

MISSING=0

report() {
    local name="$1"; shift
    if command -v "$name" >/dev/null 2>&1; then
        local version
        version="$("$@" 2>&1 | head -1)"
        printf '  OK      %-10s %s\n' "$name" "$version"
    else
        printf '  MISSING %-10s (looked in %s)\n' "$name" "$*"
        MISSING=$((MISSING + 1))
    fi
}

echo "== shell =="
printf '  bash      %s\n' "$(bash --version | head -1)"
printf '  root      %s\n' "$LXJ_ROOT"
printf '  pathconv  MSYS_NO_PATHCONV=%s\n' "${MSYS_NO_PATHCONV:-unset}"

echo
echo "== coreutils (Git for Windows) =="
report sed sed --version
report awk awk --version
report grep grep --version
report find find --version
report xargs xargs --version
report sed diff --version
report unzip unzip -v
report tar tar --version

echo
echo "== installed separately =="
report jq jq --version
report make make --version
report python python -V
report 7z 7z i

echo
echo "== this project =="
if [ -n "${LXJ_PY:-}" ] && [ -x "${LXJ_PY}" ]; then
    printf '  OK      %-10s %s\n' "engine-py" "$("$LXJ_PY" -V 2>&1)"
else
    printf '  MISSING %-10s\n' "engine-py"
    MISSING=$((MISSING + 1))
fi
if [ -f "$UE_ROOT/Engine/Build/BatchFiles/Build.bat" ]; then
    printf '  OK      %-10s %s\n' "ue" "$UE_ROOT"
else
    printf '  MISSING %-10s %s\n' "ue" "$UE_ROOT"
    MISSING=$((MISSING + 1))
fi
if editor_running; then
    echo "  editor    running"
else
    echo "  editor    not running"
fi

echo
if [ "$MISSING" -eq 0 ]; then
    echo "RESULT: all present"
else
    echo "RESULT: $MISSING missing"
fi
exit "$MISSING"
