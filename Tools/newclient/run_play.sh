#!/usr/bin/env bash
# Manual play launch for the LXJNewClient prototype (windowed game, not the editor).
# Controls: WASD move, Left Mouse / Space attack, F5 save, F9 load, R reset.
# The automated headless verification command is Tools/newclient/run_selftest.sh.
set -euo pipefail
source Tools/env.sh
UE_BIN="${UE_ROOT:-/c/Program Files/Epic Games/UE_5.8}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
[ -x "$UE_BIN" ] || die "UnrealEditor-Cmd not found: $UE_BIN"
if tasklist 2>/dev/null | grep -qi 'UnrealEditor.exe'; then
  die "close the visible Unreal Editor before launching the standalone prototype game"
fi
exec "$UE_BIN" "$(cygpath -w "$LXJ_ROOT/LingXuJie.uproject")" \
  -game /Game/NewClient/Maps/L_NewClient_Arena -windowed -ResX=1280 -ResY=720 -NoSplash
