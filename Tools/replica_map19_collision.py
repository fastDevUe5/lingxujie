"""LXJ-766: editor check for the 19 map collision / PlayerStart / minimal PIE (run inside the running editor).

    bash Tools/uepy.sh Tools/replica_map19_collision.py

Reads Saved/ReplicaMapCollision/19/command.json:
  * mode "build": apply CTF_USE_COMPLEX_AS_SIMPLE to the 29 map meshes (28 STM buckets + terrain)
    and spawn/update the single MX_PLAYERSTART actor in /Game/Maps/L_ReplicaMap19
  * mode "verify": verify the 29 trace flags, the 29 map components, PlayerStart and 53 actors
  * mode "pie-check": while PIE runs: player standing / MOVE_WALKING + optional move delta
  * mode "pie-walk": while PIE runs: add one forward input (call pie-check after a tick)
  * mode "status" (default): data-side verify
Thin wrapper over Tools/replica_map_collision.py (select_map("19")); the module default stays 17.
"""
import os
import sys

import unreal

TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
sys.modules.pop("replica_map_collision", None)
import replica_map_collision as R  # noqa: E402

R.select_map("19")
try:
    mode = R.read_command(default_mode="verify").get("mode", "verify")
    if mode == "build":
        code = R.mode_build()
    elif mode == "verify":
        code = R.mode_verify_ue()
    elif mode == "pie-check":
        code = R.mode_pie_check()
    elif mode == "pie-walk":
        code = R.mode_pie_walk()
    elif mode == "status":
        code = R.mode_verify_data()
    else:
        print("REPLICA_MAP19_COLLISION: command.json mode %r is not build/verify/pie-check/pie-walk/status"
              % mode)
        code = 2
finally:
    R.select_map("17")
print("REPLICA_MAP19_COLLISION_EXIT: %d" % code)
