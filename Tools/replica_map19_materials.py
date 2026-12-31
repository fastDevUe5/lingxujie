"""LXJ-759: editor check for the 19 map material binding (run inside the running editor).

    bash Tools/uepy.sh Tools/replica_map19_materials.py

Reads Saved/ReplicaMapMaterials/19/command.json:
  * mode "pilot": create the 2 masters + 4 ground textures + ground material + 2 MICs and bind
    slots 0/9 + terrain (<=12 saved assets, running GUI editor)
  * mode "verify" (default): read back every slot / instance / texture / terrain material
  * mode "status": print ledger existence + material asset count
  * mode "rollback" (with yes=true): delete /Game/Replica/Map/19_Materials + local ledgers
"build" is commandlet-only (batch asset rule: >12 saved assets must use the official
UnrealEditor-Cmd.exe pythonscript run with the GUI editor closed); this wrapper refuses it.
Thin wrapper over Tools/replica_map_materials.py (select_map("19")); the module default stays 17.
"""
import os
import sys

import unreal

TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
sys.modules.pop("replica_map_materials", None)
import replica_map_materials as R  # noqa: E402

R.select_map("19")
try:
    command = R.read_command(default_mode="verify")
    mode = command.get("mode", "verify")
    if mode == "pilot":
        code = R.mode_pilot()
    elif mode == "verify":
        code = R.mode_verify_ue()
    elif mode == "status":
        code = R.mode_status()
    elif mode == "rollback":
        code = R.mode_rollback(bool(command.get("yes")))
    else:
        print("REPLICA_MAP19_MATERIALS: command.json mode %r is not pilot/verify/status/rollback"
              % mode)
        code = 2
finally:
    R.select_map("17")
print("REPLICA_MAP19_MATERIALS_EXIT: %d" % code)
