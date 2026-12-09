#!/usr/bin/env bash
# Compile C++ changes into the running editor with Live Coding, without synthetic keystrokes.
#
# Why this replaced the Ctrl+Alt+F11 injection: the editor's hot key is a RawInput message window
# (Engine/Source/Developer/Windows/LiveCoding/Private/LiveCodingModule2.cpp:119-139). A keybd_event
# from a script never produces WM_INPUT, so the hot key silently does nothing - that is why
# Tools/live_compile.ps1 kept timing out after 180 s. The module's own async console command is the
# supported entry (LiveCodingModule.cpp:430-435):
#
#     LiveCoding.Compile
#
# It is deliberately not `LiveCoding.CompileSync` (LiveCodingModule.cpp:437): that blocks the game
# thread until the patch is applied, which is the wrong trade for an editor that should keep running.
#
#   bash Tools/live_compile.sh
#   bash Tools/live_compile.sh --timeout 300
#
# Expected: "Starting Live Coding compile." then "Live coding succeeded" in Saved/Logs/LingXuJie.log,
# and exit code 0. A "Live coding failed" means a compile error in our own code; the compiler text is
# printed only in the hidden Live Coding console window, not in the editor log.
#
# When Live Coding is NOT the right tool (close the editor and use UBT):
#   * the change adds or removes UPROPERTY / UFUNCTION / UCLASS members;
#   * Live Coding failed for a non-code reason;
#   * you are packaging or running a commandlet.
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

TIMEOUT=180
while [ "$#" -gt 0 ]; do
    case "$1" in
        --timeout) TIMEOUT="$2"; shift 2 ;;
        -h|--help) sed -n '2,26p' "${BASH_SOURCE[0]}"; exit 0 ;;
        *) die "unknown option: $1" ;;
    esac
done

LOG="$LXJ_ROOT/Saved/Logs/LingXuJie.log"
MODULE="$LXJ_ROOT/Binaries/Win64/UnrealEditor-LingXuJie.dll"

[ -f "$LOG" ] || die "log not found: $LOG"
editor_running || die "editor is not running: launch it first (AGENTS.md section 1)"

# Live Coding cannot patch while PIE is running (measured 2026-11-30). Stop it through MCP, then give
# the game mode one beat to tear down before the patch is requested.
EMPTY="$LXJ_ROOT/Saved/mcp_empty.json"
[ -f "$EMPTY" ] || printf '{}\n' > "$EMPTY"
py "$LXJ_ROOT/Tools/mcp.py" --toolset EditorToolset.EditorAppToolset --tool StopPIE \
    --args-file "$(cygpath -w "$EMPTY")" --out-file "$(cygpath -w "$LXJ_ROOT/Saved/mcp_pie.txt")" >/dev/null 2>&1 || true
sleep 1

OFFSET=$(wc -c < "$LOG")
BEFORE=$(stat -c '%y' "$MODULE" 2>/dev/null || printf 'unknown')

log "requesting LiveCoding.Compile (async; ${TIMEOUT}s budget)"
if ! bash "$LXJ_ROOT/Tools/uepy.sh" "$LXJ_ROOT/Tools/live_compile_cmd.py"; then
    log "could not reach the editor through MCP (is 127.0.0.1:8000 listening?)"
    exit 2
fi

DEADLINE=$((SECONDS + TIMEOUT))
RESULT=""
while [ "$SECONDS" -lt "$DEADLINE" ]; do
    sleep 1
    CHUNK=$(tail -c +$((OFFSET + 1)) "$LOG" 2>/dev/null || true)
    if printf '%s' "$CHUNK" | grep -q 'Live coding succeeded'; then
        RESULT="succeeded"
        break
    fi
    if printf '%s' "$CHUNK" | grep -q 'Live coding failed'; then
        RESULT="failed"
        break
    fi
done

if [ -z "$RESULT" ]; then
    log "no Live Coding result within ${TIMEOUT}s"
    log "  the request may not have reached the module; check Saved/mcp_pie.txt and the editor log"
    exit 4
fi

printf '%s\n' "$CHUNK" | grep -E 'Live coding|LogLiveCoding' | sed 's/^/  /' || true
AFTER=$(stat -c '%y' "$MODULE" 2>/dev/null || printf 'unknown')
log "result: Live coding ${RESULT}"
log "module mtime: ${BEFORE} -> ${AFTER} (Live Coding patches in memory, so this may not change)"

if [ "$RESULT" != "succeeded" ]; then
    log "a compile error is printed only in the Live Coding console window:"
    log "  powershell -ExecutionPolicy Bypass -File Saved\\scratch\\unhide_lc_console.ps1"
    exit 1
fi
exit 0
