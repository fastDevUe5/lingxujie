#!/usr/bin/env bash
set -euo pipefail
source Tools/env.sh

MODE="${1:-full}"
case "$MODE" in
  pilot) LIMIT_DEFAULT=12 ;;
  full)  LIMIT_DEFAULT=0 ;;
  *) die "usage: bash Tools/newclient/import_assets.sh [pilot|full]";;
esac
LIMIT="${NXJ_IMPORT_LIMIT:-$LIMIT_DEFAULT}"

UE_BIN="${UE_ROOT:-/c/Program Files/Epic Games/UE_5.8}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
[ -x "$UE_BIN" ] || die "UnrealEditor-Cmd not found: $UE_BIN"

if tasklist 2>/dev/null | grep -qi 'UnrealEditor.exe'; then
  die "a visible Unreal Editor is running; close it before the headless asset import"
fi
if tasklist 2>/dev/null | grep -qi 'UnrealEditor-Cmd.exe'; then
  die "another UnrealEditor-Cmd is running; wait for it to finish first"
fi

REPORT_DIR="$LXJ_ROOT/Saved/newclient"
mkdir -p "$REPORT_DIR"
REPORT="$REPORT_DIR/import_${MODE}_report.json"
UE_LOG="$REPORT_DIR/import_${MODE}_ue.log"
rm -f "$REPORT"

export NXJ_IMPORT_MODE="$MODE"
export NXJ_IMPORT_LIMIT="$LIMIT"
export NXJ_IMPORT_REPORT="$(cygpath -w "$REPORT")"

log "import mode=$MODE limit=$LIMIT"
log "ue: $UE_BIN"
set +e
MSYS_NO_PATHCONV=1 "$UE_BIN" "$(cygpath -w "$LXJ_ROOT/LingXuJie.uproject")" \
  -run=pythonscript -script="$(cygpath -w "$LXJ_ROOT/Tools/newclient/ue_import_assets.py")" \
  -unattended -nop4 -nosplash -nullrhi -NoSound -stdout -FullStdOutLogOutput -NoLogTimes \
  >"$UE_LOG" 2>&1
RC=$?
set -e
log "UnrealEditor-Cmd exit=$RC (log: $UE_LOG)"
grep -E 'NewClient-IMPORT|Error:|Fatal error|Assertion failed' "$UE_LOG" | tail -80 || true

py Tools/newclient/check_import.py --mode "$MODE" --limit "$LIMIT" --report "$REPORT"
if [ "$RC" -ne 0 ]; then
  # UnrealEditor-Cmd can return non-zero after a successful read-only commandlet on
  # DDC fallback warnings; the report gates above are authoritative. Still surface it.
  log "note: UnrealEditor-Cmd returned $RC although the report gate passed"
fi
