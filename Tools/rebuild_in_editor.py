"""Rebuild the level from inside the running editor, picking up the latest tool sources.

    bash Tools/uepy.sh Tools/rebuild_in_editor.py

Why this exists: `import build_level` returns the module that is already in sys.modules, so after
editing a builder the editor keeps running the old code and a rebuild looks like it ignored the
change (2026-11-29: the grass material fix appeared to do nothing for exactly this reason). Reloading
every builder module first makes "edit, rebuild, look" mean what it says.
"""

import importlib
import os
import sys
import traceback

import unreal

TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

MODULES = (
    "level_manifest",
    "build_moxiang_map",
    "place_objects",
    "place_extras",
    "place_body_test",
    "build_fx",
    "build_character",
    "apply_bucket_offsets",
    "build_level",
)

reloaded = []
for name in MODULES:
    if name in sys.modules:
        try:
            importlib.reload(sys.modules[name])
            reloaded.append(name)
        except Exception:  # noqa: BLE001 - a failed reload should be visible, not fatal
            print("reload failed for %s:" % name)
            traceback.print_exc()

unreal.log("[LingXuJie] REBUILD: reloaded %d module(s): %s"
           % (len(reloaded), ", ".join(reloaded) or "none"))

import build_level  # noqa: E402 - deliberately after the reloads

try:
    build_level.main()
    print("REBUILD OK")
except Exception:  # noqa: BLE001 - show the traceback instead of an MCP error string
    print("REBUILD FAILED")
    traceback.print_exc()
