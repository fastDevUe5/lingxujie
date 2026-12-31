"""LXJ-758: editor check for the 19 map UE import (run inside the running editor).

    bash Tools/uepy.sh Tools/replica_map19_verify.py

Reads Saved/ReplicaMapImport/19/command.json:
  * mode "verify" (default): read back the 29 /Game/Replica/Map/19 StaticMeshes against the
    Saved/ReplicaMap/19 glTF sources (positions/UV/winding/slots/colour/bounds).
  * mode "level": reopen /Game/Maps/L_ReplicaMap19, count its actors, restore the previous
    level + viewport camera.
Thin wrapper over Tools/replica_map_verify.py (select_map("19")); the module default stays 17.
"""
import os
import sys

import unreal

TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
sys.modules.pop("replica_map_verify", None)
import replica_map_verify as V  # noqa: E402

V.select_map("19")
try:
    mode = V.read_command(default_mode="verify").get("mode", "verify")
    if mode == "level":
        code = V.mode_level()
    elif mode == "verify":
        code = V.mode_verify()
    else:
        print("REPLICA_MAP19_EDITOR: command.json mode %r is not verify/level" % mode)
        code = 2
finally:
    V.select_map("17")
print("REPLICA_MAP19_EDITOR_EXIT: %d" % code)
