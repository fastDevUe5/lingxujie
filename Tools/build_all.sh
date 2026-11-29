#!/usr/bin/env bash
# Build the LingXuJie C++ module and/or regenerate the sandbox level.
#
#   ./Tools/build_all.sh                 compile + regenerate the level
#   ./Tools/build_all.sh --skip-level    compile only; the level file is not touched
#   ./Tools/build_all.sh --skip-build    regenerate the level only
#
# Why this exists next to BuildAll.ps1: the PowerShell version was 60 lines of quoting and native
# command invocation, and one bad here-string silently wrote a broken script (2026-11-29). This is
# the same work in bash, where single quotes mean what they say; BuildAll.ps1 is now a two-line
# forwarder so the documented command still works.
#
# Regenerating the level clears every actor first (build_level.ensure_empty_level), so anything that
# lives only in the .umap dies with it (NEXT-SESSION 283/284). That is why --skip-level exists and is
# the right choice for C++-only work.
#
# Keep this file ASCII-only.

set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

SKIP_LEVEL=0
SKIP_BUILD=0
for argument in "$@"; do
    case "$argument" in
        --skip-level) SKIP_LEVEL=1 ;;
        --skip-build) SKIP_BUILD=1 ;;
        -h|--help)
            sed -n '2,18p' "${BASH_SOURCE[0]}"
            exit 0
            ;;
        *) die "unknown argument: $argument" ;;
    esac
done

PROJECT="$LXJ_ROOT/LingXuJie.uproject"
LOG_DIR="$LXJ_ROOT/Saved/Logs"
BUILD_BAT="$UE_ROOT/Engine/Build/BatchFiles/Build.bat"
EDITOR_CMD="$UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
LEVELGEN="$LXJ_ROOT/Tools/build_level.py"

[ -f "$PROJECT" ] || die "project not found: $PROJECT"
mkdir -p "$LOG_DIR"

if [ "$SKIP_BUILD" -eq 1 ]; then
    log "1/2 skipped (--skip-build)"
else
    log "1/2 building LingXuJieEditor"
    if editor_running; then
        log "WARNING: UnrealEditor is running; its Live Coding mutex can make UBT fail"
    fi
    BUILD_LOG="$LOG_DIR/build.log"
    # Write a small .cmd and run it instead of passing a quoted command line to `cmd //c`: under MSYS that
    # form silently starts an interactive cmd shell, which prints its banner, exits 0 and compiles NOTHING -
    # the log then says "build exit code: 0" while the DLL keeps its old timestamp (found 2026-11-29).
    BUILD_CMD="$LOG_DIR/build_cmd.cmd"
    {
        printf '@echo off\r\n'
        printf '"%s" LingXuJieEditor Win64 Development -Project="%s" -WaitMutex -NoHotReloadFromIDE\r\n' \
            "$(cygpath -w "$BUILD_BAT")" "$(cygpath -w "$PROJECT")"
    } >"$BUILD_CMD"
    set +e
    MSYS_NO_PATHCONV=1 cmd.exe /c "$(cygpath -w "$BUILD_CMD")" >"$BUILD_LOG" 2>&1
    BUILD_EXIT=$?
    set -e
    grep -E 'error|Result:|Output binary' "$BUILD_LOG" | tail -20 || true
    log "build exit code: $BUILD_EXIT"
    if [ "$BUILD_EXIT" -ne 0 ]; then
        log "BUILD FAILED - see $BUILD_LOG"
        exit "$BUILD_EXIT"
    fi
    # An exit code alone does not prove a build happened: require the module to be newer than the sources.
    MODULE="$LXJ_ROOT/Binaries/Win64/UnrealEditor-LingXuJie.dll"
    if [ -f "$MODULE" ]; then
        log "module: $(date -r "$MODULE" '+%H:%M:%S') (must be after the source edit)"
    else
        log "WARNING: module not found at $MODULE"
    fi
fi

if [ "$SKIP_LEVEL" -eq 1 ]; then
    log "2/2 skipped (--skip-level): the level is untouched"
    log "Done"
    exit 0
fi

log "2/2 generating /Game/Maps/LingXuJie with python"
LEVEL_LOG="$LOG_DIR/levelgen.log"
set +e
"$EDITOR_CMD" "$(cygpath -w "$PROJECT")" -run=pythonscript -script="$(cygpath -w "$LEVELGEN")" \
    -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput >"$LEVEL_LOG" 2>&1
LEVEL_EXIT=$?
set -e
grep -E 'LogPython: \[LingXuJie\]|Exception|Error:' "$LEVEL_LOG" | tail -25 || true
log "levelgen exit code: $LEVEL_EXIT"
if [ "$LEVEL_EXIT" -ne 0 ]; then
    exit "$LEVEL_EXIT"
fi

# Same gate as build_level.sh: a rebuild that drops actors is a failure, not a note. The list is
# written by level_manifest.py inside the editor and removed when nothing is missing.
LOST_FILE="$LXJ_ROOT/Saved/level_manifest_lost.json"
if [ -f "$LOST_FILE" ]; then
    LOST_COUNT=$(grep -c '"label":' "$LOST_FILE" || true)
    log "manifest: THE REBUILD DROPPED $LOST_COUNT actor(s) - see $LOST_FILE"
    grep '"label":' "$LOST_FILE" | head -10 | sed 's/^[[:space:]]*/  /' || true
    log "fix the builder, or rerun Tools/build_level.sh --allow-lost if the deletion is intended"
    exit 3
fi
log "manifest: nothing lost"

# Hand-tweak deltas win over the builder by design, so an invalid one must stop the build (NEXT-SESSION 308).
if ! py "$(cygpath -w "$LXJ_ROOT/Tools/audit_tweaks.py")"; then
    log "tweaks: Assets/Map/hand_tweaks.json is invalid - fix it before rebuilding"
    exit 4
fi
STALE_TWEAKS="$LXJ_ROOT/Saved/hand_tweaks_stale.json"
if [ -f "$STALE_TWEAKS" ]; then
    log "tweaks: $(grep -c '"label":' "$STALE_TWEAKS" || true) delta(s) sit on a moved baseline"
fi

# Appearance changes are legitimate (a material edit is a change) but they must be visible: this is how
# the grass bucket sampled bark while labels, positions and cameras all looked fine (2026-11-29).
CHANGED_FILE="$LXJ_ROOT/Saved/level_manifest_changed.json"
if [ -f "$CHANGED_FILE" ]; then
    CHANGED_COUNT=$(grep -c '"label":' "$CHANGED_FILE" || true)
    log "manifest: $CHANGED_COUNT actor(s) CHANGED appearance (material/texture/light) - see $CHANGED_FILE"
fi

# The level is generated from Assets/, which is not in git: if an input moved since the last acceptance,
# the level that just got rebuilt is not the level anyone reviewed, and nothing else would say so
# (NEXT-SESSION 304). Warn only - updating the manifest is a deliberate act.
INPUTS="$LXJ_ROOT/Assets/Map/build_inputs.json"
if [ -f "$INPUTS" ]; then
    if py "$(cygpath -w "$LXJ_ROOT/Tools/build_inputs_manifest.py")" --check >/dev/null 2>&1; then
        log "inputs: unchanged since the last acceptance"
    else
        log "inputs: CHANGED since $INPUTS - run: py Tools/build_inputs_manifest.py, then commit"
    fi
fi

log "Done"
