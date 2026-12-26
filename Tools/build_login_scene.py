"""LXJ-554: rebuild L_Login from the fixed client's map-103 Tiananlou exterior scene.

Owner 2026-12-26 login-pre screenshots show the live client's login background is the 103 outside
(Tiananlou gate, blossom trees, wine flags, horses), not the 94 golden island LXJ-552 used.
This wrapper runs the creation-scene builder in `--login` mode: LEVEL=/Game/Maps/L_Login,
GameMode=LXJLoginGameMode, the full 103 arch + 36 login props + ground tile terrain, no preview
stand-in, LoginSceneCamera (18971,-2070,410 yaw -90 pitch 8.4 FOV 70 PLAYER0) and a front-lit sun
(yaw -55).

    bash Tools/uepy.sh Tools/build_login_scene.py
    # expected: LOGIN_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25
    #           terrain=True camera=1 saved=True problems=0)

The 103 assets already exist from the L_CharMake build and are reused; nothing new is created, so
this runs in the open editor (no commandlet).  It only touches /Game/Maps/L_Login.
"""

import importlib
import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
PATH = os.path.join(PROJECT, "Tools", "build_creation_scene.py")
# Editor Python keeps sys.argv and imported modules across run_python calls (LXJ-545): restore the
# argv and reload the prop plan modules so edits in this editor session are picked up.
for module_name in ("prepare_103_props", "prepare_103_prop_anim"):
    if module_name in sys.modules:
        importlib.reload(sys.modules[module_name])
previous_argv = list(sys.argv)
sys.argv = [PATH, "--login"]
try:
    with open(PATH, encoding="utf-8") as handle:
        source = handle.read()
    namespace = {"__name__": "build_creation_scene_login_run", "__file__": PATH}
    exec(compile(source, PATH, "exec"), namespace)  # noqa: S102 - project tool run in the editor
finally:
    sys.argv = previous_argv
