#!/usr/bin/env bash
# Run a Python file inside the running editor, in one command.
#
#   bash Tools/uepy.sh Tools/audit_scene.py
#   bash Tools/uepy.sh Saved/scratch/probe.py --out Saved/probe.txt
#   bash Tools/uepy.sh Tools/audit_fx.py --toolset lingxujie_tools.level_ops.LingXuJieTools
#
# This replaces the old chain: write a file, run run_python.ps1, then dig the result out of the MCP
# log. There is deliberately no --code option: passing code as a shell string is what broke files
# three times on 2026-11-29 (PowerShell strips or expands quotes before bash ever sees them). Write
# the code into a file - scratch files belong in Saved/scratch/ - and pass the file.
#
# Editor Python is needed whenever a tool imports `unreal` (149 of the 463 files under Tools/ do);
# bash cannot call that API, so this is the bridge rather than a replacement.
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

TOOLSET="lingxujie_tools.level_ops.LingXuJieTools"
OUT=""
FILE=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --out) OUT="$2"; shift 2 ;;
        --toolset) TOOLSET="$2"; shift 2 ;;
        -h|--help) sed -n '2,18p' "${BASH_SOURCE[0]}"; exit 0 ;;
        -*) die "unknown option: $1 (code goes in a file, not a string)" ;;
        *) FILE="$1"; shift ;;
    esac
done

[ -n "$FILE" ] || { sed -n '2,18p' "${BASH_SOURCE[0]}"; exit 2; }
[ -f "$FILE" ] || die "no such file: $FILE"
command -v py >/dev/null 2>&1 || die "py is missing (run Tools/doctor.sh)"

ARGS=(--toolset "$TOOLSET" --tool "run_python" --code-file "$(cygpath -w "$FILE")")
[ -n "$OUT" ] && ARGS+=(--out-file "$(cygpath -w "$OUT")")

py "$LXJ_ROOT/Tools/mcp.py" "${ARGS[@]}"
