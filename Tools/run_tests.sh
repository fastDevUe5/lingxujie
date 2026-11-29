#!/usr/bin/env bash
# Run the LingXuJie automation tests (pure logic, no editor UI needed).
#
#   "C:\Program Files\Git\bin\bash.exe" Tools/run_tests.sh
#
# Exit code: 0 = all passed, 1 = failures or no tests ran.
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
LOG="$LOG_DIR/tests.log"
REPORT_DIR="$LXJ_ROOT/Saved/TestReports"

[ -f "$PROJECT" ] || die "project not found: $PROJECT"
mkdir -p "$LOG_DIR" "$REPORT_DIR"

if editor_running; then
    log "WARNING: UnrealEditor is running; the test run starts a second instance and can fail on locks"
fi

log "running automation tests (filter: LingXuJie)"
set +e
"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" \
    "-ExecCmds=Automation RunTests LingXuJie" \
    "-TestExit=Automation Test Queue Empty" \
    "-ReportExportPath=$(cygpath -w "$REPORT_DIR")" \
    -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$LOG" 2>&1
set -e

COMPLETED=$(grep -c 'Test Completed' "$LOG" || true)
FAILED=$(grep -cE 'Result=\{Fail\}|Result=\{Error\}' "$LOG" || true)

grep 'Test Completed' "$LOG" || true
echo "----"
echo "completed=$COMPLETED failed=$FAILED log=$LOG"

if [ "${COMPLETED:-0}" -eq 0 ]; then
    log "no tests ran: check that they compile into the Editor target and the filter name is right"
    exit 1
fi
if [ "${FAILED:-0}" -gt 0 ]; then
    grep -E 'Result=\{Fail\}|Result=\{Error\}' "$LOG" || true
    exit 1
fi

log "ALL TESTS PASSED"
exit 0
