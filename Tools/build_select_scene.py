"""LXJ-540: build the fixed client's map-103 inn scene into L_CharSelect.

Tools/uepy.sh sends the file's code to the editor without an argv channel, so this wrapper sets
sys.argv = [build_creation_scene.py, "--select"] and runs the creation-scene builder in select
mode: LEVEL=/Game/Maps/L_CharSelect, GameMode=LXJSelectGameMode, no preview stand-in, plus the
SelectSceneCamera actor (post construction composition, FOV 50).

    bash Tools/uepy.sh Tools/build_select_scene.py
    # expected: SELECT_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25
    #           terrain=True camera=1 saved=True problems=0)

The 103 assets (meshes, MICs, textures, props) already exist from the L_CharMake build and are
reused; nothing new is created, so this runs in the open editor (no commandlet).
"""

import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
PATH = os.path.join(PROJECT, "Tools", "build_creation_scene.py")
sys.argv = [PATH, "--select"]

with open(PATH, encoding="utf-8") as handle:
    source = handle.read()
namespace = {"__name__": "build_creation_scene_select_run", "__file__": PATH}
exec(compile(source, PATH, "exec"), namespace)  # noqa: S102 - project tool run in the editor
