#!/usr/bin/env bash
set -euo pipefail
source Tools/env.sh

# Headless gameplay loop for the new client:
# movement -> attack/kill -> defeat counter -> save -> mutate -> load -> reset -> delete save.
UE_BIN="${UE_ROOT:-/c/Program Files/Epic Games/UE_5.8}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
[ -x "$UE_BIN" ] || die "UnrealEditor-Cmd not found: $UE_BIN"

if tasklist 2>/dev/null | grep -qi 'UnrealEditor.exe'; then
  die "a visible Unreal Editor is running; close it before the headless gameplay self-test"
fi
if tasklist 2>/dev/null | grep -qi 'UnrealEditor-Cmd.exe'; then
  die "another UnrealEditor-Cmd is running; wait for it to finish first"
fi

REPORT_DIR="$LXJ_ROOT/Saved/newclient"
mkdir -p "$REPORT_DIR"
UE_LOG="$REPORT_DIR/runtime_selftest_ue.log"
REPORT="$REPORT_DIR/runtime_selftest_report.json"
rm -f "$UE_LOG" "$REPORT"

log "ue: $UE_BIN"
log "map: /Game/NewClient/Maps/L_NewClient_Arena"
set +e
timeout 180 "$UE_BIN" "$(cygpath -w "$LXJ_ROOT/LingXuJie.uproject")" \
  -game /Game/NewClient/Maps/L_NewClient_Arena -NXJSelfTest -NXJFresh \
  -unattended -nop4 -nosplash -nullrhi -NoSound \
  -stdout -FullStdOutLogOutput -NoLogTimes \
  >"$UE_LOG" 2>&1
RC=$?
set -e
log "UnrealEditor-Cmd exit=$RC (log: $UE_LOG)"
grep -E 'NewClient\]|SELFTEST|Fatal error|Assertion failed' "$UE_LOG" | tail -80 || true

py Tools/newclient/check_selftest.py --log "$UE_LOG" --report "$REPORT" --ue-exit "$RC"
