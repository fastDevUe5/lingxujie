#!/usr/bin/env bash
# Shared environment for every .sh tool in this project. Source it, do not run it.
#
#   source "$(dirname "$0")/env.sh"
#
# It exists because three pitfalls cost real time and none of them are the tool's fault:
#
#  1. MSYS rewrites arguments that look like POSIX paths, so a UE asset path "/Game/Maps/X" reaches
#     the engine as "C:/Program Files/Git/Game/Maps/X" (measured 2026-11-29). MSYS_NO_PATHCONV=1
#     turns that off; verified with MSYS_NO_PATHCONV=1 and MSYS2_ARG_CONV_EXCL='*' both keeping
#     "/Game/Maps/LingXuJie" intact, while "//Game/..." keeps the double slash and does not work.
#  2. Git's bash and its unix tools are not on PATH by default on this machine.
#  3. There is no usable `python` on PATH: the WindowsApps entry is the Microsoft Store stub. The
#     engine bundles a working 3.11 and the harness ships one too, so this file picks whichever
#     exists instead of every script guessing.
#
# Keep this file ASCII-only.

export MSYS_NO_PATHCONV=1
export MSYS2_ARG_CONV_EXCL=''
export LANG=C.UTF-8

GIT_USR="/c/Program Files/Git/usr/bin"
case ":$PATH:" in
    *":$GIT_USR:"*) ;;
    *) export PATH="$GIT_USR:$PATH" ;;
esac

# API and hook shells do not always export Windows variables. Git Bash still has HOME, so derive the
# per-user Windows directory instead of crashing under set -u. Existing LOCALAPPDATA always wins.
if [ -z "${LOCALAPPDATA:-}" ] && [ -n "${HOME:-}" ]; then
    LOCALAPPDATA="$HOME/AppData/Local"
    export LOCALAPPDATA
fi

# Tools installed outside Git for Windows on 2026-11-29. winget writes to USER PATH, but a shell
# that was already open does not see it, so the locations are listed here explicitly: jq (JSON on the
# command line), GNU make, real Python 3.12 (the PATH python was only the Microsoft Store stub) and
# GnuWin32. Each is added only when it exists, so a machine without them still works.
for _dir in \
    "$LOCALAPPDATA/Microsoft/WinGet/Packages/jqlang.jq_Microsoft.Winget.Source_8wekyb3d8bbwe" \
    "/c/Program Files (x86)/GnuWin32/bin" \
    "/c/Program Files/7-Zip" \
    "$LOCALAPPDATA/Programs/Python/Python312" \
    "$LOCALAPPDATA/Programs/Python/Python312/Scripts"
do
    if [ -d "$_dir" ]; then
        case ":$PATH:" in
            *":$_dir:"*) ;;
            *) PATH="$_dir:$PATH" ;;
        esac
    fi
done
unset _dir
export PATH

LXJ_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export LXJ_ROOT

# Tools/bin holds `py`, the single entry point for Python. Putting it on PATH means every script in
# this project runs the same interpreter, and cygwin paths are translated on the way in.
case ":$PATH:" in
    *":$LXJ_ROOT/Tools/bin:"*) ;;
    *) PATH="$LXJ_ROOT/Tools/bin:$PATH" ;;
esac
export PATH

UE_ROOT="${UE_ROOT:-/c/Program Files/Epic Games/UE_5.8}"
export UE_ROOT

_find_python() {
    local candidate
    local home_name="${USERNAME:-${USER:-}}"
    for candidate in \
        "$UE_ROOT/Engine/Binaries/ThirdParty/Python3/Win64/python.exe" \
        "/c/Users/$home_name/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe"
    do
        if [ -x "$candidate" ]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    return 1
}

if [ -z "${LXJ_PY:-}" ]; then
    if LXJ_PY="$(_find_python)"; then
        export LXJ_PY
    else
        LXJ_PY=""
        export LXJ_PY
    fi
fi

# The engine python has no image library. The harness runtime python has Pillow, which the texture
# audits need (Tools/audit_textures.sh). Exported separately so nothing silently picks the wrong one.
if [ -z "${LXJ_IMG_PY:-}" ]; then
    LXJ_IMG_PY=""
    for _candidate in \
        "/c/Users/${USERNAME:-${USER:-}}/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe" \
        "/c/Users/${USERNAME:-${USER:-}}/AppData/Local/Programs/Python/Python312/python.exe"
    do
        if [ -x "$_candidate" ]; then
            LXJ_IMG_PY="$_candidate"
            break
        fi
    done
    unset _candidate
    export LXJ_IMG_PY
fi

log() { printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }

die() {
    log "ERROR: $*"
    exit 1
}

need() {
    command -v "$1" >/dev/null 2>&1 || die "missing tool: $1"
}

require_python() {
    [ -n "${LXJ_PY:-}" ] || die "no python found (set LXJ_PY)"
    [ -x "$LXJ_PY" ] || die "python not executable: $LXJ_PY"
}

editor_running() {
    tasklist /FI "IMAGENAME eq UnrealEditor.exe" 2>/dev/null | grep -q UnrealEditor.exe
}
